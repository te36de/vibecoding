#!/usr/bin/env python3
# ============================================================================
# mkv50to24.py -- CHANGELOG
# ----------------------------------------------------------------------------
# Version 2
#   - "mkv50to24.py selfupdate [--yes]" works like in mediathek_mkv.py (the
#     word was taken as an input file name: KeyError traceback); the option
#     form --selfupdate still works.
#   - Clear error message (no traceback) if the input file does not exist or
#     ffprobe cannot read it.
#
# Version 1
#   - First version in the vibecoding repository. Converts 50fps video that
#     is really 25p with doubled frames (24fps film/series with PAL speed-up)
#     back to 24p at the original speed:
#     video: every 2nd frame dropped (framestep=2, timestamps kept), time
#     stretched by 25/24, re-encoded at 24 fps with x265 (default CRF 25,
#     preset slow, no VBV cap), AMD GPU via hevc_amf (Windows ffmpeg, also
#     from WSL) or VA-API (native Linux); colour/HDR signalling carried over.
#     audio: every track stretched with pitch preserved (Rubber Band R3
#     engine via ffmpeg's rubberband filter, fallback atempo) and re-encoded
#     with the same codec, layout, sample rate and bitrate.
#     subtitles, chapters, attachments: stretched by mkvmerge.
#   - Output name <input>.24p.<encoder+setting>.mkv, e.g. .24p.x265crf25.mkv,
#     .24p.amfq27.mkv, .24p.amfvbr3500.mkv, .24p.vaapiq27.mkv.
#   - --vmaf / --vmaf-only: VMAF of the output against the original's kept
#     frames, summary with worst frames. --start/--duration for test clips.
#   - Runs on Linux, in WSL and natively on Windows (Python + ffmpeg.exe +
#     MKVToolNix). Checks for ffmpeg >= 9.1 and prints install guidance
#     (--ok accepts older versions). --selfupdate fetches the latest version
#     from GitHub.
# ============================================================================
"""
mkv50to24.py - convert 50fps video that is really 25p with doubled frames
(e.g. a 24fps film broadcast with PAL speed-up) back to 24p at original speed.

  video     drop every 2nd frame (framestep=2, original timestamps kept),
            stretch time by 25/24, re-encode at 24 fps (colour/HDR
            signalling taken over from the source) with
              --encoder x265   (default) libx265, CRF 25, preset slow,
                               no VBV cap
              --encoder amf    AMD GPU, hevc_amf - for Windows, natively
                               or from WSL2 (uses the Windows ffmpeg.exe)
              --encoder vaapi  AMD/Intel GPU via VA-API - for native Linux
  audio     every track stretched by 25/24 with pitch preserved, by default
            with Rubber Band's R3 ("finer") engine through ffmpeg's
            rubberband filter (the R3 flag is passed in the filter's
            'channels' bitmask; R2, the filter default, crackles on
            sustained tones). Fallback: atempo. Re-encoded with the SAME
            codec, channel layout, sample rate and bitrate as the source.
  subtitles copied, timestamps and durations stretched by mkvmerge
  chapters  stretched by mkvmerge; attachments and tags kept
  quality   --vmaf: compare the output with the original's kept frames by
            VMAF (4K model for >= 2560 px) -> <output>.vmaf.json + summary.
            --vmaf-only: only that, for an existing output.

Output: <input>.24p.x265crf25.mkv / .24p.amfq27.mkv / .24p.amfvbr<kbit>.mkv /
.24p.vaapiq27.mkv (never overwrites the input; -o sets a name).

Test clips (subtitles/chapters left out), e.g. the same 3 minutes:
  mkv50to24.py ep.mkv --start 900 --duration 180 --vmaf
  mkv50to24.py ep.mkv --start 900 --duration 180 --vmaf --encoder amf

Needs ffmpeg/ffprobe >= 9.1 (looked for in /usr/local/ffmpeg/bin, then PATH)
and mkvmerge (MKVToolNix); Python standard library only.
Keeps the even frames (0, 2, 4, ...); for material with a constant doubling
phase that gives the same pictures whichever frame of a pair is kept.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

VERSION = 2
UPDATE_URL = "https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/mkv50to24.py"
FFMPEG_RELEASES = "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases"
MIN_FFMPEG = (9, 1)

IS_WIN = os.name == "nt"
IS_WSL = (not IS_WIN) and (bool(os.environ.get("WSL_DISTRO_NAME")) or
                           "microsoft" in open("/proc/version").read().lower()
                           if os.path.exists("/proc/version") else False)

FF = FP = None

# source codec -> (ffmpeg encoder, default kbit/s per channel if unknown, extra args)
AUDIO = {
    "aac":    ("aac", 96, []),
    "ac3":    ("ac3", 96, []),
    "eac3":   ("eac3", 128, []),
    "mp2":    ("mp2", 128, []),
    "mp3":    ("libmp3lame", 128, []),
    "opus":   ("libopus", 64, []),
    "vorbis": ("libvorbis", 80, []),
    "flac":   ("flac", 0, []),
}
FALLBACK = ("eac3", 128, [])          # for codecs we cannot encode (dts, truehd, ...)

# ffprobe colour names -> x265
PRIM = {"bt709": "bt709", "bt2020": "bt2020", "bt470bg": "bt470bg", "smpte170m": "smpte170m"}
TRC = {"bt709": "bt709", "arib-std-b67": "arib-std-b67", "smpte2084": "smpte2084",
       "bt2020-10": "bt2020-10", "smpte170m": "smpte170m", "bt470bg": "bt470bg"}
MAT = {"bt709": "bt709", "bt2020nc": "bt2020nc", "bt470bg": "bt470bg", "smpte170m": "smpte170m"}
R3_CHANNELS = 0x10000000 | 0x20000000     # OptionChannelsTogether | OptionEngineFiner
VF_24P = "framestep=2,setpts=PTS*25/24,fps=24"


def out(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", **kw).stdout


def probe(path):
    if not os.path.isfile(path):
        sys.exit(f"error: {path}: no such file")
    r = subprocess.run([FP, "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True, errors="replace")
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        j = {}
    if "streams" not in j:
        sys.exit(f"error: ffprobe cannot read {path}: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    return j["streams"], j.get("format", {})


# ---------------------------------------------------------------- tools, versions, guidance

def exe(dirname, name):
    """path of program `name` in dirname (with .exe on Windows), or None."""
    for n in (name, name + ".exe"):
        p = os.path.join(dirname, n)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def ffmpeg_version(path):
    """(major, minor) or 'dev' for development builds or None if unknown."""
    first = (out([path, "-hide_banner", "-version"]) or "").splitlines()[:1]
    s = first[0] if first else ""
    m = re.search(r"version\s+n?(\d+)\.(\d+)", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    if re.search(r"version\s+(N-|\d{4}-\d{2}-\d{2}-git|git-)", s):
        return "dev"
    return None


def guidance(what, amf=False):
    """print how to get a suitable ffmpeg / mkvmerge for this platform."""
    p = lambda s="": print(s, file=sys.stderr)
    p(f"\n{what}")
    if IS_WIN:
        p("  Install in PowerShell:")
        p("    winget install Gyan.FFmpeg          (or: winget upgrade Gyan.FFmpeg)")
        p("    winget install MKVToolNix.MKVToolNix")
        p("  then open a NEW PowerShell window (PATH is only read at start).")
        return
    p(f"  Linux ffmpeg: download the 'Linux x86_64, GPL, static' build of version "
      f"{MIN_FFMPEG[0]}.{MIN_FFMPEG[1]} or newer from")
    p(f"    {FFMPEG_RELEASES}")
    p("  and unpack it so that bin/ffmpeg and bin/ffprobe are in /usr/local/ffmpeg/bin:")
    p("    mkdir -p /usr/local/ffmpeg")
    p("    tar -xJf ffmpeg-*-linux64-gpl-*.tar.xz -C /usr/local/ffmpeg --strip-components=1")
    p("  mkvmerge: apt install mkvtoolnix (Debian/Ubuntu) / emerge media-video/mkvtoolnix (Gentoo)")
    if IS_WSL and amf:
        p("  For --encoder amf (WSL) also the Windows ffmpeg - in a Windows PowerShell:")
        p("    winget install Gyan.FFmpeg          (or: winget upgrade Gyan.FFmpeg)")
        p("  and then in WSL make it reachable (ssh sessions have no Windows PATH):")
        p('    ln -sf "$(ls /mnt/c/Users/*/AppData/Local/Microsoft/WinGet/Packages/'
          'Gyan.FFmpeg*/*/bin/ffmpeg.exe | tail -1)" /usr/local/bin/ffmpeg.exe')


def check_ffmpeg(path, label, ok_flag, amf=False):
    v = ffmpeg_version(path)
    if v == "dev":
        print(f"note: {label} {path} is a development build - assumed new enough")
        return
    if v is not None and v >= MIN_FFMPEG:
        return
    have = "unknown version" if v is None else f"version {v[0]}.{v[1]}"
    msg = f"{label} {path} is {have}; {MIN_FFMPEG[0]}.{MIN_FFMPEG[1]} or newer is recommended."
    if ok_flag:
        print(f"warning: {msg} (continuing because of --ok)")
        return
    guidance(f"error: {msg}\n  Use --ok to run with it anyway.", amf)
    sys.exit(2)


def find_tools(args):
    global FF, FP
    FF, FP = exe(args.ffbin, "ffmpeg"), exe(args.ffbin, "ffprobe")
    if not (FF and FP):
        FF, FP = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not (FF and FP):
        guidance(f"error: ffmpeg/ffprobe found neither in {args.ffbin} nor in PATH.",
                 args.encoder == "amf")
        sys.exit(2)
    mkvmerge = shutil.which("mkvmerge")
    if not mkvmerge and IS_WIN:
        for d in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                  os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            c = os.path.join(d, "MKVToolNix", "mkvmerge.exe")
            if os.path.isfile(c):
                mkvmerge = c
                break
    if not mkvmerge and not (args.vmaf_only or args.dry_run):
        guidance("error: mkvmerge (MKVToolNix) not found.", args.encoder == "amf")
        sys.exit(2)
    return mkvmerge


# ---------------------------------------------------------------- audio

def bitrate(s):
    """kbit/s of a stream from ffprobe, or from the mkv BPS tags, or None."""
    for v in (s.get("bit_rate"),
              *(s.get("tags", {}).get(k) for k in ("BPS", "BPS-eng", "BPS-ENG"))):
        try:
            if v and int(v) > 0:
                return int(v) // 1000
        except ValueError:
            pass
    return None


def measured_bitrate(path, s, secs=600):
    """kbit/s of an audio stream from its packet sizes over the first `secs` seconds."""
    o = out([FP, "-v", "error", "-select_streams", str(s["index"]), "-read_intervals", f"%+{secs}",
             "-show_entries", "packet=size,duration_time", "-of", "compact=p=0", path])
    size = dur = 0.0
    for line in o.splitlines():
        kv = dict(x.split("=", 1) for x in line.split("|") if "=" in x)
        try:
            size += int(kv["size"])
            dur += float(kv["duration_time"])
        except (KeyError, ValueError):
            pass
    return int(size * 8 / dur / 1000) if dur > 1 else None


def audio_args(i, s, encoders, tempo_filter, path):
    codec = s.get("codec_name", "?")
    enc, per_ch, extra = AUDIO.get(codec, FALLBACK)
    if enc not in encoders:
        enc, per_ch, extra = FALLBACK
    ch = int(s.get("channels") or 2)
    src_kb = bitrate(s) or measured_bitrate(path, s)
    kb = src_kb or per_ch * ch
    if enc == "ac3":
        kb = min(kb, 640)
    if enc == "eac3":
        kb = min(kb, 1536)
    args = [f"-filter:a:{i}", tempo_filter, f"-c:a:{i}", enc]
    if enc != "flac":
        args += [f"-b:a:{i}", f"{kb}k"]
    args += [f"-ar:a:{i}", str(s.get("sample_rate", 48000)), f"-ac:a:{i}", str(ch)]
    if s.get("channel_layout"):
        args += [f"-channel_layout:a:{i}", s["channel_layout"]]
    desc = (f"audio {i}: {codec} {ch}ch {s.get('channel_layout', '')} {s.get('sample_rate')} Hz "
            f"{src_kb or '?'}k -> {enc}" + ("" if enc == "flac" else f" {kb}k")
            + ("" if codec in AUDIO and AUDIO[codec][0] == enc else "  (source codec not encodable)"))
    return args + extra, desc


def stretch_filter(mode, filters):
    """audio tempo filter for 24/25 with pitch preserved."""
    have_rb = " rubberband " in filters
    if mode in ("auto", "r3") and have_rb:
        # the library must honour the R3 flag: output has to differ from R2
        def h(opt):
            r = subprocess.run([FF, "-v", "error", "-f", "lavfi", "-i",
                                "aevalsrc='0.4*sin(2*PI*(300*t+15*t*t))':s=44100:d=2",
                                "-af", f"rubberband=tempo=0.96:channels={opt}", "-f", "md5", "-"],
                               capture_output=True, text=True)
            return r.stdout.strip() if r.returncode == 0 else None
        a, b = h(0x10000000), h(R3_CHANNELS)
        if a and b and a != b:
            return f"rubberband=tempo=0.96:channels={R3_CHANNELS}", "rubberband R3 (finer)"
        if mode == "r3":
            sys.exit("error: this ffmpeg's librubberband does not support the R3 engine")
    if mode == "r2" and have_rb:
        return "rubberband=tempo=0.96:pitchq=quality:channels=together", "rubberband R2"
    return "atempo=0.96", "atempo"


# ---------------------------------------------------------------- video encoders

def x265_params(v, args):
    p = ["log-level=warning", f"crf={args.crf}", f"keyint={4 * 24}", "min-keyint=24", "open-gop=0"]
    if args.maxrate:
        p += [f"vbv-maxrate={args.maxrate}", f"vbv-bufsize={args.bufsize or 2 * args.maxrate}"]
    if v.get("color_primaries") in PRIM:
        p.append(f"colorprim={PRIM[v['color_primaries']]}")
    if v.get("color_transfer") in TRC:
        p.append(f"transfer={TRC[v['color_transfer']]}")
    if v.get("color_space") in MAT:
        p.append(f"colormatrix={MAT[v['color_space']]}")
    if v.get("color_range") in ("tv", "pc"):
        p.append(f"range={'limited' if v['color_range'] == 'tv' else 'full'}")
    for sd in v.get("side_data_list", []):       # HDR10 static metadata, if present
        if sd.get("side_data_type") == "Mastering display metadata":
            def r(x):
                n, d = (x.split("/") + ["1"])[:2]
                return float(n) / float(d)
            try:
                g = lambda k, m: round(r(sd[k]) * m)
                p.append("master-display=" +
                         f"G({g('green_x', 50000)},{g('green_y', 50000)})"
                         f"B({g('blue_x', 50000)},{g('blue_y', 50000)})"
                         f"R({g('red_x', 50000)},{g('red_y', 50000)})"
                         f"WP({g('white_point_x', 50000)},{g('white_point_y', 50000)})"
                         f"L({g('max_luminance', 10000)},{g('min_luminance', 10000)})")
                p.append("hdr10=1")
            except (KeyError, ValueError, ZeroDivisionError):
                pass
        if sd.get("side_data_type") == "Content light level metadata":
            p.append(f"max-cll={sd.get('max_content', 0)},{sd.get('max_average', 0)}")
    if args.x265_params:
        p.append(args.x265_params)
    return ":".join(p)


def color_opts(v):
    a = []
    for opt, key in (("-color_primaries", "color_primaries"), ("-color_trc", "color_transfer"),
                     ("-colorspace", "color_space"), ("-color_range", "color_range")):
        if v.get(key) and v[key] != "unknown":
            a += [opt, v[key]]
    return a


def hdr10_warning(v, name):
    if any(sd.get("side_data_type") == "Mastering display metadata" for sd in v.get("side_data_list", [])):
        print(f"warning: source has HDR10 mastering metadata; the {name} path does not carry it over")


def self_tested(ffbin, enc, rc_variants, core, optional, extra, v, ten, pre=(), cwd=None):
    """test-encode 3 frames (source size/format) with these options; drop optional
    options the GPU/driver rejects (least important last in the list = dropped first),
    then try milder rate-control variants. Returns the working option list."""
    fmt = "p010le" if ten else "nv12"

    def works(opts):
        r = subprocess.run([ffbin, "-hide_banner", "-v", "error", "-nostdin"] + list(pre) +
                           ["-f", "lavfi", "-i",
                            f"testsrc2=s={v['width']}x{v['height']}:r=24:d=1,format={fmt}",
                            "-frames:v", "3"] + opts + ["-f", "null", "-"],
                           capture_output=True, text=True, errors="replace", cwd=cwd)
        lines = [l.strip() for l in r.stderr.splitlines() if l.strip()]
        enc_lines = [l for l in lines if l.startswith(f"[{enc}") or "Init() failed" in l]
        return r.returncode == 0, (enc_lines or lines)[:4]

    optional = list(optional)
    dropped, rc_i = [], 0
    while True:
        opts = rc_variants[rc_i] + core + [x for o in optional for x in o] + extra
        ok, err = works(opts)
        if ok:
            break
        if optional:
            dropped.append(" ".join(optional.pop()))
            continue
        if rc_i + 1 < len(rc_variants):
            rc_i += 1
            dropped.append("(milder rate setting)")
            continue
        sys.exit(f"error: {enc} rejects even the basic settings (AMF error 10 = not supported "
                 "by this GPU/driver, 4 = invalid argument):\n    " + "\n    ".join(err) +
                 "\n  tried: " + " ".join(opts))
    if dropped:
        print(f"note: {enc} on this GPU rejected and dropped: {', '.join(dropped)}")
    return opts


def amf_args(v, args, ten, ffwin, cwd):
    hlp = out([ffwin, "-hide_banner", "-h", "encoder=hevc_amf"], cwd=cwd)
    if "hevc_amf" not in hlp:
        sys.exit(f"error: {ffwin} has no hevc_amf encoder")
    q = int(args.amf_q)
    if args.amf_rc == "vbr":
        kb = args.amf_bitrate
        peak = min(40000, int(kb * 2.5))         # within the HEVC level 5.1 limit
        rcv = [["-c:v", "hevc_amf", "-rc", "vbr_peak", "-b:v", f"{kb}k", "-maxrate", f"{peak}k",
                "-bufsize", f"{2 * peak}k"],
               ["-c:v", "hevc_amf", "-rc", "vbr_peak", "-b:v", f"{kb}k", "-maxrate", f"{peak}k"]]
        desc = f"VBR {kb} kbit/s (peak {peak})"
    elif args.amf_rc == "qvbr":
        if "qvbr_quality_level" not in hlp:
            sys.exit(f"error: {ffwin}'s hevc_amf has no qvbr_quality_level option")
        rcv = [["-c:v", "hevc_amf", "-rc", "qvbr", "-qvbr_quality_level", str(q),
                "-b:v", b, "-maxrate", m, "-bufsize", m] for b, m in (("20M", "40M"), ("12M", "25M"))]
        desc = f"QVBR quality level {q}"
    else:
        rcv = [["-c:v", "hevc_amf", "-rc", "cqp", "-qp_i", str(max(0, q - 2)), "-qp_p", str(q)]]
        desc = f"CQP I/P {max(0, q - 2)}/{q}"
    core = ["-g", "96"]
    core += ["-profile:v", "main10", "-pix_fmt", "p010le"] if ten else ["-pix_fmt", "nv12"]
    core += color_opts(v)
    optional = []                                 # least important last
    if "-quality" in hlp:
        optional.append(["-quality", "quality"])
    if "-usage" in hlp:
        optional.append(["-usage", "transcoding"])
    if args.amf_rc != "cqp":
        if "-vbaq" in hlp:
            optional.append(["-vbaq", "1"])
        if "-preanalysis" in hlp:
            optional.append(["-preanalysis", "1"])
    elif "-qp_b" in hlp:
        optional.append(["-qp_b", str(q + 2)])
    extra = args.amf_extra.split() if args.amf_extra else []
    opts = self_tested(ffwin, "hevc_amf", rcv, core, optional, extra, v, ten, cwd=cwd)
    if "-qp_b" in opts:
        desc += f"/{q + 2}"
    hdr10_warning(v, "AMF")
    return opts, desc


def vaapi_args(v, args, ten):
    q = int(args.vaapi_q)
    pre = ["-vaapi_device", args.vaapi_device]
    rcv = [["-c:v", "hevc_vaapi", "-rc_mode", "CQP", "-qp", str(q)],
           ["-c:v", "hevc_vaapi", "-qp", str(q)]]
    core = ["-g", "96"] + (["-profile:v", "main10"] if ten else []) + color_opts(v)
    fmt = "p010" if ten else "nv12"
    # the self-test needs the upload to the GPU too
    test_core = ["-vf", f"format={fmt},hwupload"] + core
    opts = self_tested(FF, "hevc_vaapi", rcv, test_core, [], [], v, ten, pre=pre)
    i = opts.index("-vf")                         # the real run sets the filter itself
    del opts[i:i + 2]
    hdr10_warning(v, "VA-API")
    return pre, opts, f"CQP {q}", f"format={fmt},hwupload"


# ---------------------------------------------------------------- Windows ffmpeg from WSL

def find_ffwin(arg):
    cands = [arg] if arg else []
    cands += [shutil.which("ffmpeg.exe"), "/usr/local/bin/ffmpeg.exe"]
    cands += sorted(glob.glob("/mnt/c/Users/*/AppData/Local/Microsoft/WinGet/Packages/"
                              "Gyan.FFmpeg*/*/bin/ffmpeg.exe"), reverse=True)
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def ensure_interop():
    """WSL needs WSL_INTEROP to start Windows programs; ssh sessions don't get it."""
    if os.environ.get("WSL_INTEROP") or not os.path.isdir("/run/WSL"):
        return
    socks = [os.path.join("/run/WSL", f) for f in os.listdir("/run/WSL") if f.endswith("_interop")]
    if socks:
        os.environ["WSL_INTEROP"] = max(socks, key=os.path.getmtime)


def win_tempdir(ffwin=None):
    """Windows %TEMP% as a Linux path: Windows programs may not write into WSL directories
    (they act as the default WSL user, not root), but can always write there."""
    cmd = shutil.which("cmd.exe") or "/mnt/c/Windows/System32/cmd.exe"   # not in PATH under ssh
    try:
        r = subprocess.run([cmd, "/c", "echo %TEMP%"], capture_output=True, text=True,
                           cwd="/mnt/c" if os.path.isdir("/mnt/c") else None, timeout=20)
        w = r.stdout.strip().splitlines()[-1].strip() if r.stdout.strip() else ""
        if w and "%" not in w and shutil.which("wslpath"):
            d = subprocess.run(["wslpath", "-u", w], capture_output=True, text=True).stdout.strip()
            if d and os.path.isdir(d) and os.access(d, os.W_OK):
                return d
    except (OSError, subprocess.SubprocessError, IndexError):
        pass
    skip = {"default", "default user", "public", "all users", "defaultuser0"}
    cands = [c for c in glob.glob("/mnt/c/Users/*/AppData/Local/Temp")
             if c.split("/")[4].lower() not in skip and os.access(c, os.W_OK)]
    if ffwin and ffwin.startswith("/mnt/c/Users/"):
        mine = [c for c in cands if c.split("/")[4] == ffwin.split("/")[4]]
        if mine:
            return mine[0]
    return max(cands, key=os.path.getmtime) if cands else None


def winpath(p):
    p = os.path.abspath(p)
    if not shutil.which("wslpath"):
        return p
    return subprocess.run(["wslpath", "-w", p], capture_output=True, text=True).stdout.strip() or p


# ---------------------------------------------------------------- VMAF

def vmaf_eval(orig, dst, width, duration, subsample, threads, start=0):
    """VMAF of dst (24p) against the original's kept frames (every 2nd, 50p)."""
    model = "vmaf_4k_v0.6.1" if width >= 2560 else "vmaf_v0.6.1"
    log = dst + ".vmaf.json"
    if " libvmaf " not in out([FF, "-hide_banner", "-filters"]):
        print(f"\nVMAF: {FF} has no libvmaf filter - skipped")
        return None
    # the log path goes into the filter graph, where ':' '\' ''' are special (Windows
    # drive letters, odd file names): write to a plain name in a temp dir, move it later
    tdir = tempfile.mkdtemp(prefix="mkv50to24.")
    lavfi = (f"[0:v:0]settb=1/24,setpts=N[d];[1:v:0]framestep=2,settb=1/24,setpts=N[r];"
             f"[d][r]libvmaf=model=version={model}:n_threads={threads}:n_subsample={subsample}"
             f":shortest=1:log_fmt=json:log_path=vmaf.json")
    cmd = [FF, "-hide_banner", "-v", "warning", "-stats", "-nostdin", "-i", os.path.abspath(dst)]
    if duration:
        cmd += ["-t", str(duration)]
    if start:
        cmd += ["-ss", str(start)]
    cmd += ["-i", os.path.abspath(orig), "-lavfi", lavfi, "-f", "null", "-"]
    print(f"\nVMAF ({model}, every {subsample}. frame) -> {log}")
    t0 = time.time()
    rc = subprocess.run(cmd, cwd=tdir).returncode
    tlog = os.path.join(tdir, "vmaf.json")
    if rc or not os.path.exists(tlog):
        print("VMAF run failed")
        shutil.rmtree(tdir, ignore_errors=True)
        return None
    shutil.move(tlog, log)
    shutil.rmtree(tdir, ignore_errors=True)
    with open(log) as f:
        j = json.load(f)
    fr = [(x["metrics"]["vmaf"], x.get("frameNum", i * subsample)) for i, x in enumerate(j["frames"])]
    v = sorted(x for x, _ in fr)
    k = max(1, len(v) // 100)
    mean = j.get("pooled_metrics", {}).get("vmaf", {}).get("mean", sum(v) / len(v))
    print(f"VMAF ({len(v)} frames, {(time.time() - t0) / 60:.1f} min): mean {mean:.2f}  min {v[0]:.2f}  "
          f"1%low {sum(v[:k]) / k:.2f}  5% {v[len(v) // 20]:.2f}")
    worst = sorted(fr)[:5]
    print("  worst frames (output time): " + ", ".join(
        f"{x:.1f}@{int(n / 24 // 60)}:{n / 24 % 60:04.1f}" for x, n in worst))
    return mean


# ---------------------------------------------------------------- selfupdate

def selfupdate(assume_yes=False):
    """compare with the version on GitHub; after approval replace this file"""
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen(UPDATE_URL, timeout=30) as r:
            new = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        print(f"selfupdate: cannot fetch {UPDATE_URL}: HTTP {e.code}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"selfupdate: cannot fetch {UPDATE_URL}: {e}", file=sys.stderr)
        return 1
    m = re.search(r"^VERSION = (\d+)", new, re.M)
    if not m:
        print("selfupdate: no VERSION found in the GitHub file, not updating", file=sys.stderr)
        return 1
    remote = int(m.group(1))
    if remote == VERSION:
        print(f"ok: version {VERSION} is the latest")
        return 0
    if remote < VERSION:
        print(f"ok: running version {VERSION} is newer than GitHub's version {remote}")
        return 0
    print(f"version {remote} is available (running {VERSION}). Changes:")
    for v in range(remote, VERSION, -1):          # changelog entries of newer versions
        cm = re.search(r"^# Version %d\n(.*?)(?=^# Version \d+\n|^# =+)" % v, new, re.M | re.S)
        if cm:
            print(f"  Version {v}:")
            for line in cm.group(1).splitlines():
                if line.strip("# "):
                    print("  " + line[1:].rstrip())
    try:
        compile(new, UPDATE_URL, "exec")
    except SyntaxError as e:
        print(f"selfupdate: downloaded file does not compile ({e}), not updating", file=sys.stderr)
        return 1
    me = os.path.realpath(__file__)
    if not assume_yes:
        if not sys.stdin.isatty():
            print("selfupdate: no terminal to ask for approval; run with --yes", file=sys.stderr)
            return 1
        if input(f"Replace {me} with version {remote}? [y/N] ").strip().lower() not in ("y", "yes"):
            print("not updated")
            return 0
    backup = me + f".v{VERSION}"
    tmp = os.path.join(os.path.dirname(me), "." + os.path.basename(me) + ".new")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    os.chmod(tmp, os.stat(me).st_mode)
    shutil.copy2(me, backup)
    os.replace(tmp, me)                           # atomic on the same filesystem
    print(f"updated {me} to version {remote} (previous version kept as {os.path.basename(backup)})")
    return 0


# ---------------------------------------------------------------- main

def out_tag(args):
    if args.encoder == "amf":
        return {"vbr": f"amfvbr{args.amf_bitrate}", "qvbr": f"amfqvbr{args.amf_q}"}.get(
            args.amf_rc, f"amfq{args.amf_q}")
    if args.encoder == "vaapi":
        return f"vaapiq{args.vaapi_q}"
    return f"x265crf{args.crf}"


def main():
    global FF, FP
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(line_buffering=True, errors="backslashreplace")
    ap = argparse.ArgumentParser(
        description="50fps (25p doubled) -> 24p at original speed, pitch-corrected audio, "
                    "stretched subtitles/chapters.",
        epilog="GPU encoders: --encoder amf for an AMD GPU on Windows (natively, or from WSL2 "
               "through the Windows ffmpeg.exe); --encoder vaapi for an AMD/Intel GPU on native "
               f"Linux. Needs ffmpeg >= {MIN_FFMPEG[0]}.{MIN_FFMPEG[1]} ({FFMPEG_RELEASES}, "
               "Windows: winget install Gyan.FFmpeg) and mkvmerge (MKVToolNix).")
    ap.add_argument("input", nargs="?")
    ap.add_argument("-o", "--output", help="output (default <input>.24p.<encoder+setting>.mkv)")
    ap.add_argument("--ffbin", default="/usr/local/ffmpeg/bin",
                    help="dir with ffmpeg/ffprobe (default /usr/local/ffmpeg/bin, else PATH)")
    ap.add_argument("--ok", action="store_true", help=f"accept an ffmpeg older than "
                                                       f"{MIN_FFMPEG[0]}.{MIN_FFMPEG[1]}")
    ap.add_argument("--encoder", choices=["x265", "amf", "vaapi"], default="x265",
                    help="x265 (default), amf (AMD GPU, Windows/WSL), vaapi (AMD/Intel GPU, native Linux)")
    ap.add_argument("--crf", default="25", help="x265 CRF (default 25)")
    ap.add_argument("--preset", default="slow", help="x265 preset (default slow)")
    ap.add_argument("--maxrate", type=int, default=0, help="x265 VBV max rate kbit/s (default 0 = no cap)")
    ap.add_argument("--bufsize", type=int, default=0, help="x265 VBV buffer kbit (default 2 x maxrate)")
    ap.add_argument("--x265-params", default="", help="extra x265 params")
    ap.add_argument("--ffwin", help="Windows ffmpeg.exe for --encoder amf in WSL (default: found automatically)")
    ap.add_argument("--amf-q", default="27", help="AMF QP for cqp / quality level for qvbr (default 27)")
    ap.add_argument("--amf-rc", choices=["cqp", "vbr", "qvbr"], default="cqp",
                    help="AMF rate control: cqp (--amf-q), vbr (peak-limited VBR with VBAQ, "
                         "--amf-bitrate), qvbr (not supported by all GPUs); default cqp")
    ap.add_argument("--amf-bitrate", type=int, default=4000, help="target kbit/s for --amf-rc vbr (default 4000)")
    ap.add_argument("--amf-extra", default="", help="extra ffmpeg options for hevc_amf")
    ap.add_argument("--vaapi-device", default="/dev/dri/renderD128", help="VA-API device (default /dev/dri/renderD128)")
    ap.add_argument("--vaapi-q", default="27", help="VA-API constant QP (default 27)")
    ap.add_argument("--start", type=float, default=0,
                    help="start at N seconds (test clips; subtitles/chapters left out)")
    ap.add_argument("--duration", type=float, default=0, help="only N seconds of input (for testing)")
    ap.add_argument("--stretch", choices=["auto", "r3", "r2", "atempo"], default="auto",
                    help="audio time-stretch: auto = rubberband R3 if available, else atempo")
    ap.add_argument("--dry-run", "-n", action="store_true", help="only show what would be done")
    ap.add_argument("--vmaf", action="store_true", help="after converting, compare with the original by VMAF")
    ap.add_argument("--vmaf-only", action="store_true", help="only VMAF-compare an existing output")
    ap.add_argument("--vmaf-subsample", type=int, default=5,
                    help="score every N-th frame (default 5; 1 = all, slower)")
    ap.add_argument("--selfupdate", action="store_true",
                    help="update this script from GitHub (asks first); also: mkv50to24.py selfupdate")
    ap.add_argument("--yes", action="store_true", help="with --selfupdate: do not ask")
    ap.add_argument("--version", action="version", version=f"mkv50to24.py version {VERSION}")
    args = ap.parse_args()

    if args.selfupdate or args.input == "selfupdate":   # also as a command word, like mediathek_mkv.py
        return selfupdate(args.yes)
    if not args.input:
        ap.print_help()
        return 2
    if not os.path.isfile(args.input):
        sys.exit(f"error: {args.input}: no such file")

    mkvmerge = find_tools(args)
    check_ffmpeg(FF, "ffmpeg", args.ok, args.encoder == "amf")

    dst = args.output or os.path.splitext(args.input)[0] + f".24p.{out_tag(args)}.mkv"
    if os.path.realpath(dst) == os.path.realpath(args.input):
        sys.exit("error: output would overwrite the input")
    vtmp, atmp = dst + ".tmp-v.mkv", dst + ".tmp-a.mkv"
    if args.vmaf_only:
        if not os.path.exists(dst):
            sys.exit(f"error: {dst} does not exist")
        st, _ = probe(args.input)
        w = next(s["width"] for s in st if s["codec_type"] == "video")
        return 0 if vmaf_eval(args.input, dst, w, args.duration, args.vmaf_subsample,
                              os.cpu_count() or 4, args.start) is not None else 1

    streams, fmt = probe(args.input)
    vids = [s for s in streams if s["codec_type"] == "video"
            and not s.get("disposition", {}).get("attached_pic")]
    auds = [s for s in streams if s["codec_type"] == "audio"]
    subs = [s for s in streams if s["codec_type"] == "subtitle"]
    if not vids:
        sys.exit("error: no video stream")
    v = vids[0]
    n, d = v.get("avg_frame_rate", "0/1").split("/")
    fps = float(n) / float(d) if float(d) else 0
    if abs(fps - 50) > 0.5:
        sys.exit(f"error: video is {fps:.3f} fps, expected 50")
    filters = out([FF, "-hide_banner", "-filters"])
    encoders = {l.split()[1] for l in out([FF, "-hide_banner", "-encoders"]).splitlines()
                if len(l.split()) > 1 and l.startswith(" ")}
    if args.encoder == "x265" and "libx265" not in encoders:
        guidance(f"error: {FF} has no libx265 encoder.")
        sys.exit(2)
    tempo, tempo_name = stretch_filter(args.stretch, filters)
    ten = "10" in v.get("pix_fmt", "") or "12" in v.get("pix_fmt", "")
    pix = "yuv420p10le" if ten else "yuv420p"

    print(f"{args.input}: {v['codec_name']} {v['width']}x{v['height']} {v.get('pix_fmt')} {fps:g} fps, "
          f"{float(fmt.get('duration', 0)) / 60:.1f} min; {len(auds)} audio, {len(subs)} subtitle tracks")
    seek = ["-ss", str(args.start)] if args.start else []
    dur = ["-t", str(args.duration)] if args.duration else []
    vcwd = None
    if args.encoder == "amf":
        if IS_WIN:                                # native Windows: the ffmpeg in use is ffmpeg.exe
            ffwin, inp, vout = FF, args.input, vtmp
        else:
            ffwin = find_ffwin(args.ffwin)
            if not ffwin:
                guidance("error: Windows ffmpeg.exe not found (--ffwin PATH).", amf=True)
                sys.exit(2)
            ensure_interop()
            vcwd = "/mnt/c" if os.path.isdir("/mnt/c") else None    # no UNC working dir for .exe
            check_ffmpeg(ffwin, "Windows ffmpeg", args.ok, amf=True)
            td = win_tempdir(os.path.realpath(ffwin))
            if td:
                vtmp = os.path.join(td, f"mkv50to24.{os.getpid()}.tmp-v.mkv")
            inp, vout = winpath(args.input), winpath(vtmp)
        va, vdesc = amf_args(v, args, ten, ffwin, vcwd)
        print(f"video : keep every 2nd frame, x25/24 -> 24 fps, AMD hevc_amf {vdesc} ({ffwin})")
        print(f"        {' '.join(va)}")
        vcmd = [ffwin, "-hide_banner", "-v", "warning", "-stats", "-nostdin", "-y"] + seek + dur + \
               ["-i", inp, "-map", f"0:{v['index']}", "-an", "-sn", "-dn", "-map_chapters", "-1",
                "-filter:v", VF_24P, "-enc_time_base:v", "demux"] + va + [vout]
    elif args.encoder == "vaapi":
        if IS_WIN:
            sys.exit("error: --encoder vaapi is for native Linux; on Windows use --encoder amf")
        pre, va, vdesc, upload = vaapi_args(v, args, ten)
        print(f"video : keep every 2nd frame, x25/24 -> 24 fps, VA-API hevc_vaapi {vdesc} ({args.vaapi_device})")
        print(f"        {' '.join(va)}")
        vcmd = [FF, "-hide_banner", "-v", "warning", "-stats", "-nostdin", "-y"] + pre + seek + dur + \
               ["-i", args.input, "-map", f"0:{v['index']}", "-an", "-sn", "-dn", "-map_chapters", "-1",
                "-filter:v", f"{VF_24P},{upload}", "-enc_time_base:v", "demux"] + va + [vtmp]
    else:
        xp = x265_params(v, args)
        print(f"video : keep every 2nd frame, x25/24 -> 24 fps, x265 {args.preset} {pix}")
        print(f"        x265-params {xp}")
        vcmd = [FF, "-hide_banner", "-v", "warning", "-stats", "-nostdin", "-y"] + seek + dur + \
               ["-i", args.input, "-map", f"0:{v['index']}", "-an", "-sn", "-dn", "-map_chapters", "-1",
                "-filter:v", VF_24P, "-enc_time_base:v", "demux",
                "-c:v", "libx265", "-preset", args.preset, "-pix_fmt", pix, "-x265-params", xp, vtmp]
    print(f"audio : tempo 0.96 via {tempo_name}")
    aargs = []
    for i, s in enumerate(auds):
        a, desc = audio_args(i, s, encoders, tempo, args.input)
        aargs += a
        print(f"  {desc}")
    acmd = None
    if auds:
        acmd = [FF, "-hide_banner", "-v", "warning", "-nostdin", "-y"] + seek + dur + ["-i", args.input] + \
               [f for s in auds for f in ("-map", f"0:{s['index']}")] + \
               ["-vn", "-sn", "-dn", "-map_chapters", "-1"] + aargs + [atmp]
    mm = [mkvmerge or "mkvmerge", "-q", "-o", dst, "--no-chapters", "--no-attachments",
          "--no-global-tags", vtmp]
    if acmd:
        mm += ["--no-chapters", "--no-attachments", "--no-global-tags", atmp]
    if args.start:
        print("subs/chapters: left out (--start)")
    else:
        print("subs/chapters/attachments: from the original, timestamps x25/24 by mkvmerge")
        mm += ["-D", "-A", "--no-buttons", "--sync", "-1:0,25/24", "--chapter-sync", "0,25/24", args.input]
    print(f"output: {dst}")
    if args.dry_run:
        for c in (vcmd, acmd, mm):
            if c:
                print("\n" + " ".join(f"'{x}'" if (" " in x or "(" in x or "\\" in x) else x for x in c))
        return 0

    t0 = time.time()
    if acmd:
        print(f"\naudio -> {atmp}")
        if subprocess.run(acmd).returncode:
            sys.exit("ffmpeg (audio) failed")
    print(f"video -> {vtmp}")
    tv = time.time()
    if subprocess.run(vcmd, cwd=vcwd).returncode:
        sys.exit("ffmpeg (video) failed")
    tv = time.time() - tv
    print(f"mkvmerge -> {dst}")
    r = subprocess.run(mm)
    if r.returncode >= 2:                      # 1 = warnings only
        sys.exit("mkvmerge failed")
    for f in (vtmp, atmp):
        if os.path.exists(f):
            os.unlink(f)

    # report
    s2, f2 = probe(dst)
    d_in = args.duration or (float(fmt.get("duration", 0)) - args.start)
    v2 = [s for s in s2 if s["codec_type"] == "video"][0]
    sizes = [int(p.split("=")[1]) for p in out([FP, "-v", "error", "-select_streams", "v:0",
                                                "-show_entries", "packet=size", "-of", "default=nw=1",
                                                dst]).split() if p.startswith("size=")]
    vbytes, nfr = sum(sizes), len(sizes)
    d_out = nfr / 24 if nfr else float(f2.get("duration", 0))
    print(f"\ndone in {(time.time() - t0) / 60:.1f} min (video encode {tv / 60:.1f} min"
          + (f", {nfr / tv:.1f} fps" if tv and nfr else "") + f"): {dst}  {os.path.getsize(dst) / 1e6:.0f} MB "
          f"(input {os.path.getsize(args.input) / 1e6:.0f} MB); video {vbytes / 1e6:.1f} MB = "
          f"{vbytes * 8 / d_out / 1e6 if d_out else 0:.2f} Mbit/s")
    if d_in:
        print(f"  video {v2.get('avg_frame_rate')} fps; duration {d_in:.1f}s -> {d_out:.1f}s "
              f"(x{d_out / d_in:.4f}, expected x{25 / 24:.4f})")
    if args.vmaf:
        vmaf_eval(args.input, dst, v["width"], args.duration * 25 / 24 if args.duration else 0,
                  args.vmaf_subsample, os.cpu_count() or 4, args.start)
    return 0


if __name__ == "__main__":
    sys.exit(main())

# ============================================================================
# PROMPTS TO REPRODUCE THIS SCRIPT (version 2)
# ----------------------------------------------------------------------------
# MAINTENANCE RULE: whenever a new version of this script is generated,
#   1. increase VERSION and add an entry to the CHANGELOG at the top,
#   2. update this prompt list so that it, given alone to an assistant,
#      reproduces the new version (merge new requirements into the prompts,
#      do not just append a history of fixes).
#
# Prompt 1:
#   Write a Python 3 program "mkv50to24.py" (standard library only, external
#   tools ffmpeg/ffprobe and mkvmerge) that converts a 50fps video file which
#   is really 25p with every frame doubled (a 24fps film/series broadcast
#   with PAL speed-up) back to 24p at the original speed, output MKV:
#   - video: keep every 2nd frame with framestep=2 (keeps original
#     timestamps and sets the rate for the encoder), then
#     setpts=PTS*25/24,fps=24 and -enc_time_base:v demux, so the timing and
#     audio sync stay exact (do not use setpts=N/(25*TB) or -r, they lose a
#     non-zero start time or round it). Refuse input that is not ~50 fps.
#   - audio: every track stretched to the new length with pitch preserved
#     and re-encoded with the same codec, channel count/layout, sample rate
#     and bitrate as the source (bitrate from ffprobe bit_rate, MKV BPS tags,
#     else measured from the first 10 minutes of packets; AC3 max 640k,
#     E-AC3 max 1536k, FLAC lossless, unencodable codecs like DTS/TrueHD ->
#     E-AC3 with a note).
#   - Audio and video are encoded in two separate ffmpeg runs into temporary
#     MKVs; mkvmerge then combines them with the original's subtitles,
#     chapters, attachments and tags, all stretched by 25/24
#     (--sync -1:0,25/24 and --chapter-sync 0,25/24 on the original with
#     -D -A); mkvmerge exit code 1 = warnings only. Temp files removed.
#   - Report at the end: total time, video encode time and fps, output and
#     input size, video size and Mbit/s (from the output's video packets),
#     input vs output duration (from the video frame count / 24) with the
#     expected ratio 25/24.
#   - Never overwrite the input. -n/--dry-run prints the analysis and the
#     exact ffmpeg/mkvmerge commands. A missing or unreadable input file
#     gives a one-line error, not a traceback.
#
# Prompt 2 (video encoders):
#   --encoder x265 (default): libx265, --crf 25, --preset slow, no VBV cap by
#   default (--maxrate/--bufsize optional: a broadcaster's streaming cap like
#   4.5 Mbit/s starves hard scenes when re-encoding), keyint 96, min-keyint
#   24, open-gop 0, 10-bit output for 10-bit sources, colour primaries /
#   transfer / matrix / range and HDR10 mastering-display and max-cll taken
#   from ffprobe into x265-params, --x265-params for extras.
#   --encoder amf: AMD GPU via hevc_amf of a Windows ffmpeg.exe, natively on
#   Windows or from WSL2. Rate control --amf-rc cqp (default; --amf-q 27 ->
#   qp_i q-2, qp_p q, qp_b q+2), vbr (vbr_peak, --amf-bitrate kbit/s, peak
#   2.5x but <= 40 Mbit/s for HEVC level 5.1, with VBAQ) or qvbr (quality
#   level --amf-q, limits 20M/40M). Use only options the build lists in
#   "-h encoder=hevc_amf". Before the real run test-encode 3 frames of
#   testsrc2 at the source size/format with the option set; if the GPU
#   rejects it, drop optional options one by one (pre-analysis first, then
#   VBAQ / qp_b, usage, quality), then try milder rate limits; print what
#   was dropped, and on total failure the encoder's own error lines (AMF
#   error 10 = not supported, 4 = invalid argument). Pass colour signalling
#   with -color_primaries/-color_trc/-colorspace/-color_range, main10 +
#   p010le for 10-bit, warn that HDR10 mastering metadata is not carried.
#   In WSL: find ffmpeg.exe (--ffwin, PATH, /usr/local/bin/ffmpeg.exe,
#   winget's Gyan.FFmpeg package folder); set WSL_INTEROP to the newest
#   /run/WSL/*_interop socket if missing (ssh sessions); convert paths with
#   wslpath -w; run it with cwd /mnt/c; write its temp output into the
#   Windows %TEMP% (cmd.exe called by full path, falls back to the user's
#   AppData/Local/Temp, never Default/Public profiles), because Windows
#   programs act as the default WSL user and may not write into the target
#   directory.
#   --encoder vaapi: native Linux, hevc_vaapi on --vaapi-device
#   (/dev/dri/renderD128), -vaapi_device, filter ...,format=p010|nv12,hwupload,
#   -rc_mode CQP -qp --vaapi-q (27), same 3-frame self-test.
#   The help text says: amf for AMD on Windows (native or WSL), vaapi for
#   native Linux.
#
# Prompt 3 (audio stretch):
#   Use ffmpeg's rubberband filter with tempo=0.96 and Rubber Band's R3
#   ("finer") engine: the filter has no engine option, but passes its
#   options as one bitmask, so set channels=805306368 (OptionChannelsTogether
#   0x10000000 | OptionEngineFiner 0x20000000). Check at startup with a
#   2-second test tone that the output differs from R2 (library >= 3);
#   otherwise fall back to atempo=0.96 (measured cleaner than R2, whose
#   periodic level ripple crackles on sustained/gliding tones).
#   --stretch auto|r3|r2|atempo.
#
# Prompt 4 (quality check and test clips):
#   --start S / --duration D limit the conversion to that stretch of the
#   input (-ss and -t as input options; subtitles/chapters left out with
#   --start). --vmaf after converting and --vmaf-only for an existing
#   output: libvmaf of the output against the original's kept frames:
#   [0]settb=1/24,setpts=N[d];[1]framestep=2,settb=1/24,setpts=N[r];
#   libvmaf with model vmaf_4k_v0.6.1 for >= 2560 px wide else vmaf_v0.6.1,
#   n_subsample (--vmaf-subsample 5), shortest=1, JSON log written as plain
#   "vmaf.json" in a temp dir used as cwd (paths in filter graphs break on
#   ':' and '\'), then moved to <output>.vmaf.json. Print mean, min, 1% low
#   (mean of the worst 1%), 5% percentile and the 5 worst frames with
#   output time. Skip with a note if ffmpeg has no libvmaf.
#
# Prompt 5 (names, platforms, ffmpeg check):
#   Default output name <input>.24p.<tag>.mkv with tag x265crf<crf>,
#   amfq<q>, amfvbr<kbit>, amfqvbr<q> or vaapiq<q>; -o overrides.
#   Find ffmpeg/ffprobe in --ffbin (/usr/local/ffmpeg/bin, also *.exe),
#   else PATH; mkvmerge in PATH, on Windows also in Program Files\MKVToolNix.
#   Must run natively on Windows (os.name nt: no WSL steps; --encoder amf
#   uses the ffmpeg in use) as well as on Linux and in WSL; stdout/stderr
#   line-buffered with errors="backslashreplace".
#   Require ffmpeg >= 9.1 (parse "ffmpeg version [n]X.Y"; development
#   builds "N-..." or date-git are accepted with a note; check the Windows
#   ffmpeg.exe too in WSL amf mode). If none is found or it is older, print
#   install guidance and exit 2; --ok continues with a warning for an older
#   version. Guidance: Linux/WSL: the "Linux x86_64, GPL, static" build from
#   https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases unpacked into
#   /usr/local/ffmpeg (tar -xJf ... -C /usr/local/ffmpeg
#   --strip-components=1), mkvtoolnix via apt/emerge; WSL with amf: in
#   PowerShell winget install Gyan.FFmpeg, then ln -sf the winget
#   ffmpeg.exe to /usr/local/bin/ffmpeg.exe; Windows: winget install
#   Gyan.FFmpeg and MKVToolNix.MKVToolNix, new PowerShell window.
#
# Prompt 6:
#   Add a changelog comment at the top (numeric versions, VERSION constant)
#   and this prompt list at the end, and keep both updated with every new
#   version. Add "selfupdate [--yes]" (as command word in place of the
#   input file, and as option --selfupdate) and --version: fetch
#   https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/
#   mkv50to24.py (plain raw URL, no GitHub API), compare VERSION, show the
#   changelog entries of newer versions, check that the file compiles, ask
#   (or --yes; no terminal -> refuse), keep the old file as <name>.v<N> and
#   replace atomically.
# ============================================================================
