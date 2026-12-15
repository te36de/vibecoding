#!/usr/bin/env python3
# ============================================================================
# mkv50to24.py -- CHANGELOG
# ----------------------------------------------------------------------------
# Version 11
#   - x265 defaults from VMAF tests (x265opt.py): preset fast, CRF 21 for
#     1080p and smaller, CRF 27 above (4K). --crf / --preset still override.
#   - convert copies everything it prints (and the output of ffmpeg and
#     mkvmerge) into <output>.log next to the output file.
#
# Version 10
#   - Undo version 9: in-run VMAF works for AMF too (Goldfinger: all 158388
#     frames scored, 11.2 min in total instead of ~17 with a separate run).
#     The single "[hevc] VPS 0 does not exist" at the start is harmless (the
#     first packet reaches the loopback decoder before the headers); a note
#     says so. Keeps -header_insertion_mode idr / repeat-headers=1 (v8).
#
# Version 9
#   - convert --vmaf with --encoder amf: VMAF is measured in a separate run
#     after the encode again. In the AMF run the loopback decoder kept
#     reporting "VPS 0 does not exist" even with -header_insertion_mode idr;
#     the AMF encode takes only minutes, so the second pass costs little.
#     In-run VMAF stays for x265 (and VA-API), where the encode takes hours.
#
# Version 8
#   - convert --vmaf (in-run): the encoder now also writes the HEVC
#     parameter sets (VPS/SPS/PPS) into the stream at every keyframe
#     (hevc_amf -header_insertion_mode idr, x265 repeat-headers=1), so the
#     loopback decoder that feeds VMAF can decode it ("VPS 0 does not exist":
#     for MKV the encoders otherwise put them only into the file header,
#     which the loopback decoder does not get).
#
# Version 7
#   - Fix convert --vmaf with in-run measurement (version 6): the VMAF
#     filter graph's output was unlabelled, so ffmpeg attached it to the
#     video encode ("Simple and complex filtering cannot be used together");
#     it is now labelled and mapped explicitly to the null output.
#
# Version 6
#   - GPU QP default by resolution: 22 for Full HD and smaller sources, 27
#     for 4K (--amf-q / --vaapi-q). Measured on a grainy 1080p film: QP 27
#     gave VMAF worst-1% 88, QP 22 gave 93 at ~83% of the source size.
#   - convert --vmaf measures VMAF inside the encode run (loopback decoding,
#     ffmpeg >= 7.1 with libvmaf in the encoding ffmpeg, for AMF the Windows
#     ffmpeg.exe); otherwise, as before, in a separate run afterwards.
#   - VMAF results (convert --vmaf and vmafcheck) now come with an
#     assessment: more than needed / transparent / slight losses in hard
#     scenes / visible losses likely, and a concrete suggestion for the
#     quality setting (e.g. "try --amf-q 24 for a smaller file").
#
# Version 5
#   - Help reorganised: "mkv50to24.py -h" explains the commands with
#     examples, "mkv50to24.py COMMAND -h" shows that command's options in
#     groups (output, encoder, x265, AMD, VA-API, audio, test clips/quality,
#     tools) with a longer description and examples. Options now follow the
#     command (mkv50to24.py convert ep.mkv --encoder x265).
#
# Version 4
#   - convert: new default --encoder auto: on Windows and in WSL the AMD GPU
#     encoder (hevc_amf through the Windows ffmpeg.exe) is used if it is
#     there, recent enough and passes a 3-frame test encode at the source's
#     size and format; otherwise, and on native Linux, x265. The decision
#     and its reason are printed; --encoder x265 forces the CPU encoder.
#     (AMF is ~35x faster, but needs ~35% more size for the same quality.)
#
# Version 3
#   - The first parameter is now always a command:
#       convert     the conversion (what the script did so far)
#       pitchcheck  is the audio pitch-corrected? (A440 tuning of the music,
#                   from pitchcheck.py, now built in; --track N)
#       vmafcheck   VMAF of existing outputs (replaces --vmaf-only); without
#                   -o it measures every <input>.24p.*.mkv
#       selfupdate  update from GitHub
#   - Audio: --stretch = slow down with pitch preserved (R3, else atempo;
#     method with --stretch-method), --no-stretch = plain resampling, which
#     lowers the pitch back to the original (for an uncorrected speed-up;
#     artifact-free). Without either, convert first runs pitchcheck on audio
#     track 0 and uses its result for all tracks; if the result is unclear,
#     convert stops and asks for --stretch or --no-stretch.
#   - mkvmerge's chapter option only when the source has chapters (otherwise
#     a note instead of mkvmerge's confusing "track ID -2" warning).
#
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
#     stretched by 25/24, re-encoded at 24 fps with x265 (then default CRF
#     25, preset slow, no VBV cap), AMD GPU via hevc_amf (Windows ffmpeg, also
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
              --encoder auto   (default) amf if usable (Windows/WSL with
                               an AMD GPU), else x265
              --encoder x265   libx265, preset fast, CRF 21 (<= 1080p) /
                               27 (above), no VBV cap
              --encoder amf    AMD GPU, hevc_amf - for Windows, natively
                               or from WSL2 (uses the Windows ffmpeg.exe)
              --encoder vaapi  AMD/Intel GPU via VA-API - for native Linux
  audio     every track slowed down by 24/25: either (--no-stretch) by plain
            resampling, which also lowers the pitch to the original, or
            (--stretch) with pitch preserved, by default
            with Rubber Band's R3 ("finer") engine through ffmpeg's
            rubberband filter (the R3 flag is passed in the filter's
            'channels' bitmask; R2, the filter default, crackles on
            sustained tones). Fallback: atempo. Re-encoded with the SAME
            codec, channel layout, sample rate and bitrate as the source.
  subtitles copied, timestamps and durations stretched by mkvmerge
  chapters  stretched by mkvmerge; attachments and tags kept
  quality   --vmaf: compare the output with the original's kept frames by
            VMAF (4K model for >= 2560 px) -> <output>.vmaf.json + summary.
            Command vmafcheck: only that, for existing outputs.

Output: <input>.24p.x265crf21.mkv / .24p.amfq27.mkv / .24p.amfvbr<kbit>.mkv /
.24p.vaapiq27.mkv (never overwrites the input; -o sets a name), and <output>.log with everything
the conversion printed.

Commands (always the first parameter):
  mkv50to24.py convert ep.mkv [options]     the conversion
  mkv50to24.py pitchcheck ep.mkv [--track N]  was the audio pitch-corrected?
  mkv50to24.py vmafcheck ep.mkv [-o out.mkv]  VMAF of existing outputs
  mkv50to24.py selfupdate [--yes]

Audio pitch: --stretch slows down with pitch preserved (broadcaster
pitch-corrected the 25p audio), --no-stretch resamples, lowering the pitch
back to the original (uncorrected speed-up). Without either, convert runs
pitchcheck on audio track 0 first and stops if the result is unclear.

Test clips (subtitles/chapters left out), e.g. the same 3 minutes:
  mkv50to24.py convert ep.mkv --start 900 --duration 180 --vmaf
  mkv50to24.py convert ep.mkv --start 900 --duration 180 --vmaf --encoder amf

Needs ffmpeg/ffprobe >= 9.1 (looked for in /usr/local/ffmpeg/bin, then PATH)
and mkvmerge (MKVToolNix); Python standard library only.
Keeps the even frames (0, 2, 4, ...); for material with a constant doubling
phase that gives the same pictures whichever frame of a pair is kept.
"""
import argparse
import array
import atexit
import cmath
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

try:
    import numpy as np          # optional, only for a faster FFT in pitchcheck
except ImportError:
    np = None

VERSION = 11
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


def has_chapters(path):
    j = json.loads(out([FP, "-v", "error", "-show_chapters", "-of", "json", path]) or "{}")
    return bool(j.get("chapters"))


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
    if not mkvmerge and args.command == "convert" and not args.dry_run:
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
    """tempo_filter None = --no-stretch: resample, playback rate x24/25, pitch down."""
    codec = s.get("codec_name", "?")
    if tempo_filter is None:
        sr = int(s.get("sample_rate") or 48000)
        tempo_filter = (f"asetrate={sr * 24 // 25},aresample={sr}" if sr * 24 % 25 == 0
                        else f"asetrate={sr}*24/25,aresample={sr}")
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


# ---------------------------------------------------------------- pitchcheck
#
# Film/series music is practically always tuned to the A = 440 Hz semitone grid
# (orchestras sometimes 442-443 Hz = +8..+12 cents). An uncorrected speed-up by
# 25/24 moves every note +70.7 cents off that grid (equivalently -29.3). Find the
# sustained tones (spectral peaks stable over consecutive windows) in stretches
# spread over the track, measure their deviation from the nearest A440 semitone
# and look at the dominant deviation.

P_RATE = 11025          # analysis sample rate (Nyquist 5.5 kHz)
P_N = 8192              # FFT size: 0.74 s, 1.35 Hz bins
P_HOP = P_N // 2
P_FMIN, P_FMAX = 110.0, 1800.0
SPEEDUP_CENTS = 1200 * math.log2(25 / 24)      # +70.67
_tw = {}


def fft(x):
    """iterative radix-2 FFT of a list of floats (len power of 2), returns complex list."""
    n = len(x)
    if n not in _tw:
        _tw[n] = [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)]
        bits = n.bit_length() - 1
        _tw[(n, "rev")] = [int(f"{i:0{bits}b}"[::-1], 2) for i in range(n)]
    tw, rev = _tw[n], _tw[(n, "rev")]
    a = [complex(x[r]) for r in rev]
    size = 2
    while size <= n:
        half, step = size // 2, n // size
        for start in range(0, n, size):
            k = 0
            for j in range(start, start + half):
                t = tw[k] * a[j + half]
                a[j + half] = a[j] - t
                a[j] = a[j] + t
                k += step
        size *= 2
    return a


def magnitude(frame, win):
    if np is not None:
        return list(np.abs(np.fft.rfft(np.asarray(frame) * win)))
    spec = fft([s * w for s, w in zip(frame, win)])
    return [abs(c) for c in spec[: len(frame) // 2 + 1]]


def p_decode(path, track, start, length):
    cmd = [FF, "-v", "error", "-nostdin", "-ss", str(start), "-t", str(length), "-i", path,
           "-map", f"0:a:{track}", "-ac", "1", "-ar", str(P_RATE), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = array.array("h")
    a.frombytes(raw[: len(raw) // 2 * 2])
    return [v / 32768.0 for v in a]


def p_peaks(mag):
    """(freq, strength) of clear local spectral peaks in [P_FMIN, P_FMAX]."""
    lo, hi = int(P_FMIN * P_N / P_RATE), int(P_FMAX * P_N / P_RATE)
    seg = sorted(mag[lo:hi])
    floor = seg[len(seg) // 2] if seg else 0           # median = noise floor
    top = seg[-1] if seg else 0
    res = []
    if top <= 0 or top < 8 * floor:
        return res
    for k in range(lo + 1, hi - 1):
        m = mag[k]
        if m > mag[k - 1] and m >= mag[k + 1] and m > 0.08 * top and m > 6 * floor:
            a, b, c = (math.log(mag[k - 1] + 1e-12), math.log(m), math.log(mag[k + 1] + 1e-12))
            den = a - 2 * b + c
            q = 0.5 * (a - c) / den if den else 0.0      # parabolic interpolation
            res.append(((k + q) * P_RATE / P_N, m / floor))
    return res


def cents_dev(f):
    """deviation of f from the nearest A440 semitone, in cents [-50, 50)."""
    return (1200 * math.log2(f / 440.0) + 50) % 100 - 50


def p_analyze(samples, tonal, spectrum_sum):
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / (P_N - 1)) for i in range(P_N)]
    prev = []
    for st in range(0, len(samples) - P_N, P_HOP):
        mag = magnitude(samples[st:st + P_N], win)
        for k in range(min(len(mag), len(spectrum_sum))):
            spectrum_sum[k] += mag[k]
        pk = p_peaks(mag)
        for f, w in pk:              # sustained: also present (within 8 cents) in the previous window
            if any(abs(1200 * math.log2(f / g)) < 8 for g, _ in prev):
                tonal.append((cents_dev(f), math.log(w), f))
        prev = pk


def circular(devs):
    """weighted circular mean (cents) and concentration R (0..1) of deviations mod 100."""
    sx = sy = sw = 0.0
    for d, w, _ in devs:
        a = 2 * math.pi * d / 100
        sx += w * math.cos(a)
        sy += w * math.sin(a)
        sw += w
    if not sw:
        return 0.0, 0.0
    return math.atan2(sy, sx) * 100 / (2 * math.pi), math.hypot(sx, sy) / sw


def wrap(c):
    return (c + 50) % 100 - 50


def pitch_check(path, track=0, segments=24, seglen=15, start=-1, length=0, verbose=True):
    """returns 'corrected', 'uncorrected' or 'unclear' (+ mean cents, concentration)."""
    streams, fmt = probe(path)
    auds = [x for x in streams if x["codec_type"] == "audio"]
    if track >= len(auds):
        sys.exit(f"error: {path} has only {len(auds)} audio track(s)")
    a = auds[track]
    dur = float(fmt.get("duration", 0))
    print(f"pitchcheck: audio track {track}: {a.get('codec_name')} {a.get('channels')}ch "
          f"{a.get('sample_rate')} Hz {a.get('tags', {}).get('title', '')} "
          f"[{a.get('tags', {}).get('language', '')}]"
          + ("" if np is not None else "  (pure-Python FFT, a bit slower)"))
    spans = [(start, length or seglen)] if start >= 0 else \
            [(dur * (i + 0.5) / segments, seglen) for i in range(segments)]
    tonal, spec, per_seg = [], [0.0] * (P_N // 2 + 1), []
    for i, (st, ln) in enumerate(spans):
        before = len(tonal)
        p_analyze(p_decode(path, track, st, ln), tonal, spec)
        m, r = circular(tonal[before:])
        per_seg.append((st, len(tonal) - before, m, r))
        print(f"\r  analyzing {i + 1}/{len(spans)} ...", end="", flush=True)
    print()
    if len(tonal) < 50:
        print("  too few sustained tones found (little music?)")
        return "unclear", 0.0, 0.0
    mean, R = circular(tonal)
    if verbose:
        hist = [0.0] * 10
        for d, w, _ in tonal:
            hist[int((d + 50) // 10) % 10] += w
        mx = max(hist)
        print(f"\nsustained tones: {len(tonal)}; deviation from the A440 grid (cents, weighted):")
        for i, h in enumerate(hist):
            lo = -50 + 10 * i
            mark = (" <- uncorrected speed-up (-29)" if lo <= -29.3 < lo + 10 else
                    " <- A440 (0)" if lo <= 0 < lo + 10 else
                    " <- A442/443 (+8..+12)" if lo == 10 else "")
            print(f"  {lo:+4d}..{lo + 10:+4d}  {'#' * int(50 * h / mx):50s}{mark}")
        strong = [x for x in per_seg if x[1] >= 30 and x[3] >= 0.15]
        if strong:
            print("  per stretch (clear tuning only): " +
                  ", ".join(f"{int(st // 60)}:{int(st % 60):02d} {m:+.0f}" for st, _, m, _ in strong))
    if R < 0.08:
        res, text = "unclear", "no consistent tuning found (too little music, or not on an A440 grid)"
    elif -12 <= mean <= 20:
        res, text = "corrected", "ORIGINAL PITCH - pitch-corrected (or never sped up): use --stretch"
    elif -42 <= mean <= -17:
        res, text = ("uncorrected", f"UNCORRECTED SPEED-UP - pitch ~{SPEEDUP_CENTS:.0f} cents (4%) too high: "
                                    "use --no-stretch (resampling restores the original pitch)")
    else:
        res, text = "unclear", f"dominant deviation {mean:+.0f} cents fits neither case"
    print(f"pitchcheck: dominant deviation {mean:+.1f} cents, concentration {R:.2f} "
          f"(>0.15 = clear) -> {text}")
    if verbose:
        print(f"  (after plain resampling to 24p the music would sit at {wrap(mean - SPEEDUP_CENTS):+.0f} cents)")
        bin_hz = P_RATE / P_N

        def level(f):
            k = round(f / bin_hz)
            return spec[k] / (sorted(spec[k - 15:k + 16])[15] + 1e-12)
        found = [f"{f:g} Hz ({x:.0f}x)" for f, x in ((f, level(f)) for f in (50.0, 52.08, 60.0, 62.5)) if x > 4]
        print("  mains hum: " + (", ".join(found) + "  (60->62.5 / 50->52.1 Hz would mean an "
                                                     "uncorrected speed-up)" if found else "none found"))
    return res, mean, R


# ---------------------------------------------------------------- video encoders

def x265_params(v, args):
    p = ["log-level=warning", f"crf={args.crf}", f"keyint={4 * 24}", "min-keyint=24", "open-gop=0"]
    if getattr(args, "vmaf", False):
        p.append("repeat-headers=1")        # in-band VPS/SPS/PPS for the in-run VMAF decoder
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
    if getattr(args, "vmaf", False) and "-header_insertion_mode" in hlp:
        core += ["-header_insertion_mode", "idr"]   # in-band VPS/SPS/PPS for the in-run VMAF decoder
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

def vmaf_eval(orig, dst, width, duration, subsample, threads, start=0, setting=None):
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
    return vmaf_report(log, subsample, time.time() - t0, setting)


def setting_of(args):
    """(option, value, +1 if a higher value gives a smaller file / -1 if larger) or None."""
    if args.encoder == "x265":
        return "--crf", float(args.crf), +1
    if args.encoder == "amf":
        if args.amf_rc == "cqp":
            return "--amf-q", float(args.amf_q), +1
        if args.amf_rc == "vbr":
            return "--amf-bitrate", float(args.amf_bitrate), -1
        return None
    if args.encoder == "vaapi":
        return "--vaapi-q", float(args.vaapi_q), +1
    return None


def setting_from_name(path):
    m = re.search(r"\.24p\.(x265crf|amfq|vaapiq|amfvbr)(\d+(?:\.\d+)?)\.mkv$", path)
    if not m:
        return None
    opt = {"x265crf": "--crf", "amfq": "--amf-q", "vaapiq": "--vaapi-q", "amfvbr": "--amf-bitrate"}[m.group(1)]
    return opt, float(m.group(2)), (-1 if opt == "--amf-bitrate" else +1)


def suggest(setting, better):
    """the setting moved `better` steps towards quality (negative: towards a smaller file);
    one step = 2 for CRF/QP (lower = better), x1.25 for a bitrate."""
    opt, val, dirn = setting
    if opt == "--amf-bitrate":
        return f"{opt} {int(round(val * 1.25 ** better / 100) * 100)}"
    return f"{opt} {val - dirn * 2 * better:g}"


def assess(st, setting):
    """plain-language reading of the VMAF numbers. Reference points (streaming industry):
    VMAF 95 is on average indistinguishable from the source, 93 is the usual 'good enough'
    target (indistinguishable or noticeable-but-not-annoying), differences below ~2 points
    are not visible, ~6 points is a just noticeable difference."""
    m, l1 = st["mean"], st["low1"]
    lines = []
    if m >= 97 and l1 >= 95:
        lines.append("MORE THAN NEEDED: overall and even the hardest scenes are above 95 "
                     "(indistinguishable from the source) - bits are spent on quality nobody sees.")
        if setting:
            lines.append(f"  suggestion: for a smaller file try {suggest(setting, -1)} "
                         "(should stay invisible), then check again")
    elif m >= 95 and l1 >= 93:
        lines.append("TRANSPARENT: overall >= 95 (indistinguishable from the source), the hardest "
                     "1% of frames >= 93 ('good enough') - no visible difference expected. Keep it.")
    elif m >= 95:
        lines.append(f"MOSTLY TRANSPARENT: overall >= 95, but the hardest 1% of frames reach only "
                     f"{l1:.1f} (< 93): in demanding scenes (grain, dark gradients, fast motion) "
                     "slight losses may be visible when looking closely.")
        if setting:
            lines.append(f"  suggestion: for archive quality try {suggest(setting, +1)}")
    elif m >= 93:
        lines.append(f"GOOD ENOUGH, NOT TRANSPARENT: overall {m:.1f} - most viewers will not "
                     "notice, but it is not indistinguishable from the source.")
        if setting:
            lines.append(f"  suggestion: for invisible losses try {suggest(setting, +1)}")
    else:
        lines.append(f"VISIBLE LOSSES LIKELY: overall {m:.1f} is below the usual 93 target.")
        if setting:
            lines.append(f"  suggestion: try {suggest(setting, +2)} (or more)")
    if st["min"] < l1 - 5:
        lines.append(f"  note: the minimum ({st['min']:.1f}) is far below the worst 1% - isolated "
                     "moments (cuts, flashes); look at the worst frames listed above on screen.")
    lines.append("  (VMAF 95 ~ indistinguishable from the source, 93 ~ 'good enough', < 2 points "
                 "difference not visible, ~6 points just noticeable; VMAF is lenient with banding "
                 "in dark scenes and with grain, especially on HDR material)")
    return lines


def vmaf_report(log, subsample, elapsed, setting=None):
    with open(log) as f:
        j = json.load(f)
    fr = [(x["metrics"]["vmaf"], x.get("frameNum", i * subsample)) for i, x in enumerate(j["frames"])]
    if not fr:
        print("VMAF: no frames scored")
        return None
    v = sorted(x for x, _ in fr)
    k = max(1, len(v) // 100)
    mean = j.get("pooled_metrics", {}).get("vmaf", {}).get("mean", sum(v) / len(v))
    st = {"mean": mean, "min": v[0], "low1": sum(v[:k]) / k, "p5": v[len(v) // 20]}
    print(f"VMAF ({len(v)} frames, {elapsed / 60:.1f} min): mean {mean:.2f}  min {v[0]:.2f}  "
          f"1%low {st['low1']:.2f}  5% {st['p5']:.2f}")
    worst = sorted(fr)[:5]
    print("  worst frames (output time): " + ", ".join(
        f"{x:.1f}@{int(n / 24 // 60)}:{n / 24 % 60:04.1f}" for x, n in worst))
    for line in assess(st, setting):
        print(line)
    return st


def inline_vmaf_ok(enc_ff, cwd):
    """can the encoding ffmpeg measure VMAF in the same run? (loopback decoding: >= 7.1)"""
    ver = ffmpeg_version(enc_ff)
    if not (ver == "dev" or (ver is not None and ver >= (7, 1))):
        return False
    return " libvmaf " in out([enc_ff, "-hide_banner", "-filters"], cwd=cwd)


def inline_vmaf_args(width, vidx, subsample, threads):
    """second output of the encode run: decode the encoder's output again (-dec 0:0) and
    compare it with the same kept source frames; log as plain vmaf.json in the cwd."""
    model = "vmaf_4k_v0.6.1" if width >= 2560 else "vmaf_v0.6.1"
    return ["-dec", "0:0", "-filter_complex",
            f"[0:{vidx}]framestep=2,settb=1/24,setpts=N[r];[dec:0]settb=1/24,setpts=N[d];"
            f"[d][r]libvmaf=model=version={model}:n_threads={threads}:n_subsample={subsample}"
            f":shortest=1:log_fmt=json:log_path=vmaf.json[vmaf]",
            "-map", "[vmaf]", "-f", "null", "-"], model       # labelled: unlabelled outputs go to output 0


# ---------------------------------------------------------------- log file

class Tee:
    """copy everything written to stdout/stderr - by Python and by the ffmpeg/mkvmerge
    child processes, which inherit the file descriptors - into a log file. Until the
    file name is known the lines are kept in memory. Progress lines that ffmpeg
    overwrites with \\r end up in the log only in their final form."""

    def __init__(self):
        self.lines, self.f, self.threads, self.saved = [], None, [], []
        self.lock = threading.Lock()

    def start(self):
        for fd in (1, 2):
            sys.stdout.flush()
            sys.stderr.flush()
            r, w = os.pipe()
            orig = os.dup(fd)
            os.dup2(w, fd)
            os.close(w)
            self.saved.append((fd, orig))
            t = threading.Thread(target=self.pump, args=(r, orig), daemon=True)
            t.start()
            self.threads.append(t)
        atexit.register(self.stop)

    def pump(self, r, orig):
        buf = b""
        while True:
            data = os.read(r, 65536)
            if not data:
                break
            os.write(orig, data)
            buf += data
            while True:
                i, j = buf.find(b"\n"), buf.find(b"\r")
                if i < 0 and j < 0:
                    break
                if j >= 0 and (i < 0 or j < i):
                    if buf[j + 1:j + 2] == b"\n":        # \r\n (Windows) = end of line
                        buf = buf[:j] + buf[j + 1:]
                        continue
                    buf = buf[j + 1:]                   # overwritten progress line
                    continue
                self.add(buf[:i].decode("utf-8", "replace"))
                buf = buf[i + 1:]
        if buf:
            self.add(buf.decode("utf-8", "replace"))
        os.close(r)

    def add(self, line):
        with self.lock:
            if self.f:
                self.f.write(line + "\n")
                self.f.flush()
            else:
                self.lines.append(line)

    def to_file(self, path):
        if not self.saved:
            return
        with self.lock:
            try:
                self.f = open(path, "w", encoding="utf-8")
                self.f.write("\n".join(self.lines) + ("\n" if self.lines else ""))
                self.lines = []
            except OSError as e:
                os.write(self.saved[-1][1], f"note: cannot write log {path}: {e}\n".encode())
        print(f"log   : {path}")

    def stop(self):
        if not self.saved:
            return
        sys.stdout.flush()
        sys.stderr.flush()
        for fd, orig in self.saved:              # closes the pipes' write ends ...
            os.dup2(orig, fd)
        for t in self.threads:                   # ... (children have exited) -> pumps end
            t.join(timeout=5)
        for _, orig in self.saved:
            os.close(orig)
        self.saved = []
        if self.f:
            self.f.close()


TEE = Tee()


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

def auto_encoder(args, v, ten):
    """--encoder auto: AMD hevc_amf on Windows/WSL if it really works, else x265."""
    if not (IS_WIN or IS_WSL):
        return "x265", "native Linux (use --encoder vaapi explicitly for the GPU)"
    ffwin = FF if IS_WIN else find_ffwin(args.ffwin)
    if not ffwin:
        return "x265", "no Windows ffmpeg.exe found"
    cwd = None
    if IS_WSL:
        ensure_interop()
        cwd = "/mnt/c" if os.path.isdir("/mnt/c") else None
    ver = ffmpeg_version(ffwin)
    if ver != "dev" and (ver is None or ver < MIN_FFMPEG) and not args.ok:
        return "x265", (f"Windows ffmpeg {ffwin} is older than {MIN_FFMPEG[0]}.{MIN_FFMPEG[1]} "
                        f"(--ok accepts it)")
    if "hevc_amf" not in out([ffwin, "-hide_banner", "-encoders"], cwd=cwd):
        return "x265", f"{ffwin} has no hevc_amf"
    fmt = "p010le" if ten else "nv12"
    r = subprocess.run([ffwin, "-hide_banner", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                        f"testsrc2=s={v['width']}x{v['height']}:r=24:d=1,format={fmt}", "-frames:v", "3",
                        "-c:v", "hevc_amf", "-rc", "cqp", "-qp_i", "25", "-qp_p", "27",
                        "-pix_fmt", fmt, "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace", cwd=cwd)
    if r.returncode:
        return "x265", "hevc_amf test encode failed (no usable AMD GPU)"
    return "amf", f"AMD hevc_amf works via {ffwin}"


def out_tag(args):
    if args.encoder == "amf":
        q = args.amf_q or "27"
        return {"vbr": f"amfvbr{args.amf_bitrate}", "qvbr": f"amfqvbr{q}"}.get(args.amf_rc, f"amfq{q}")
    if args.encoder == "vaapi":
        return f"vaapiq{args.vaapi_q or 27}"
    return f"x265crf{args.crf or 21}"    # also for "auto" before it is resolved


COMMANDS = ("convert", "pitchcheck", "vmafcheck", "selfupdate")


def vmafcheck(args, dst_default):
    """VMAF of -o, or of every existing <input>.24p.*.mkv."""
    if args.output:
        outs = [args.output]
    else:
        stem = os.path.splitext(args.input)[0]
        outs = sorted(f for f in glob.glob(glob.escape(stem) + ".24p.*.mkv")
                      if ".tmp-" not in f)
    if not outs:
        sys.exit(f"error: no output {os.path.splitext(args.input)[0]}.24p.*.mkv found; "
                 f"give it with -o")
    st, _ = probe(args.input)
    w = next(x["width"] for x in st if x["codec_type"] == "video")
    res = []
    for o in outs:
        print(f"\n=== {o}")
        r = vmaf_eval(args.input, o, w, args.duration, args.vmaf_subsample, os.cpu_count() or 4, args.start,
                      setting_from_name(o))
        if r is None:
            return 1
        res.append((o, os.path.getsize(o), r))
    if len(res) > 1:
        print(f"\n{'output':60s} {'MB':>7s} {'mean':>6s} {'min':>6s} {'1%low':>6s} {'5%':>6s}")
        for o, size, r in res:
            print(f"{os.path.basename(o)[-60:]:60s} {size / 1e6:7.0f} {r['mean']:6.2f} {r['min']:6.2f} "
                  f"{r['low1']:6.2f} {r['p5']:6.2f}")
    return 0


def main():
    global FF, FP
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(line_buffering=True, errors="backslashreplace")
    # the first parameter must be a command; help old-style calls along
    first = next((x for x in sys.argv[1:] if not x.startswith("-")), None)
    if first and first not in COMMANDS and os.path.exists(first):
        sys.exit(f"error: the first parameter must be a command ({', '.join(COMMANDS)}), e.g.\n"
                 f"  {os.path.basename(sys.argv[0])} convert {first}")
    me = os.path.basename(sys.argv[0])
    RF = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(
        prog=me, formatter_class=RF,
        usage=f"{me} COMMAND [options] ...   ({me} COMMAND -h for the options of a command)",
        description=f"""\
Convert 50fps video that is really 25p with every frame doubled (a 24fps film
or series broadcast with PAL speed-up, e.g. from ARD/ZDF Mediathek) back to
24p at the original speed: video re-encoded at 24 fps, audio slowed down by
24/25 (with or without pitch correction, decided automatically), subtitles
and chapters stretched to match.

commands:
  convert FILE      do the conversion -> FILE.24p.<encoder+setting>.mkv
                      {me} convert ep.mkv
                      {me} convert ep.mkv --encoder x265 --crf 23
                      {me} convert ep.mkv --start 900 --duration 180 --vmaf
  pitchcheck FILE   was the 25p audio pitch-corrected by the broadcaster?
                    (decides --stretch / --no-stretch; convert runs it itself)
                      {me} pitchcheck ep.mkv
  vmafcheck FILE    VMAF quality of existing outputs FILE.24p.*.mkv against
                    the original, with a comparison table
                      {me} vmafcheck ep.mkv
  selfupdate        update this script from GitHub
                      {me} selfupdate""",
        epilog=f"""\
Needs ffmpeg/ffprobe >= {MIN_FFMPEG[0]}.{MIN_FFMPEG[1]} (searched in /usr/local/ffmpeg/bin, then PATH;
Linux builds: {FFMPEG_RELEASES},
Windows: winget install Gyan.FFmpeg) and mkvmerge (MKVToolNix).
Version {VERSION}.""")
    ap.add_argument("--version", action="version", version=f"mkv50to24.py version {VERSION}")
    sub = ap.add_subparsers(dest="command", metavar="COMMAND")

    def add_tools(parser):                                    # shared by the file commands, listed last
        tg = parser.add_argument_group("tools")
        tg.add_argument("--ffbin", default="/usr/local/ffmpeg/bin", metavar="DIR",
                        help="directory with ffmpeg/ffprobe (default /usr/local/ffmpeg/bin, else PATH)")
        tg.add_argument("--ok", action="store_true",
                        help=f"run even with an ffmpeg older than {MIN_FFMPEG[0]}.{MIN_FFMPEG[1]}")

    # ---- convert
    cv = sub.add_parser("convert", formatter_class=RF,
                        help="do the conversion",
                        usage=f"{me} convert FILE [options]",
                        description=f"""\
Convert FILE (50 fps, really 25p with doubled frames) to 24p at the original
speed and write FILE.24p.<tag>.mkv, tag = encoder + setting, e.g. x265crf21,
amfq27, amfvbr3500, vaapiq27. The input is never overwritten.

  video:  every 2nd frame dropped, timing stretched by 25/24, re-encoded at
          24 fps; colour/HDR signalling taken over. Encoder default "auto":
          the AMD GPU (hevc_amf) when usable on Windows/WSL, else x265.
          GPU QP default: 22 for Full HD and smaller, 27 for 4K.
  audio:  every track slowed down by 24/25 and re-encoded with its own codec,
          layout, sample rate and bitrate. Without --stretch/--no-stretch,
          pitchcheck on audio track 0 decides; if it is unclear, convert stops.
  subs, chapters, attachments: taken over, timestamps stretched by mkvmerge.

examples:
  {me} convert ep.mkv                         everything automatic
  {me} convert ep.mkv --encoder x265          CPU: smaller file, much slower
  {me} convert ep.mkv --encoder amf --amf-q 25
  {me} convert ep.mkv --no-stretch            audio was sped up uncorrected
  {me} convert ep.mkv -n                      show the plan and commands only
  {me} convert ep.mkv --start 900 --duration 180 --vmaf   3-minute test clip
  {me} convert ep.mkv --vmaf                  with quality check and assessment""")
    cv.add_argument("input", metavar="FILE", help="the 50fps source file")
    g = cv.add_argument_group("output")
    g.add_argument("-o", "--output", metavar="OUT", help="output file (default FILE.24p.<tag>.mkv)")
    g.add_argument("-n", "--dry-run", action="store_true",
                   help="only print the analysis and the ffmpeg/mkvmerge commands")
    g = cv.add_argument_group("video encoder")
    g.add_argument("--encoder", choices=["auto", "x265", "amf", "vaapi"], default="auto",
                   help="auto (default): amf when usable on Windows/WSL, else x265; "
                        "x265: CPU, best quality per size, slow; amf: AMD GPU on Windows (natively "
                        "or from WSL), ~35x faster, ~35%% larger at the same quality; "
                        "vaapi: AMD/Intel GPU on native Linux")
    g = cv.add_argument_group("x265 (--encoder x265)")
    g.add_argument("--crf", default=None,
                   help="quality, lower = better and larger (default 21 for 1080p and smaller, "
                        "27 above; from VMAF tests: mean >= 95, 1%% low > 90)")
    g.add_argument("--preset", default="fast",
                   help="speed/efficiency preset (default fast: in VMAF tests the same quality "
                        "per size as medium/slow within invisible margins, 2.5-3x faster than slow)")
    g.add_argument("--maxrate", type=int, default=0, metavar="KBIT",
                   help="VBV peak rate cap in kbit/s (default 0 = none; a broadcaster's streaming "
                        "cap like 4500 starves hard scenes)")
    g.add_argument("--bufsize", type=int, default=0, metavar="KBIT", help="VBV buffer (default 2 x maxrate)")
    g.add_argument("--x265-params", default="", metavar="P", help="extra x265 parameters, a=b:c=d")
    g = cv.add_argument_group("AMD GPU (--encoder amf, Windows or WSL)")
    g.add_argument("--amf-q", default=None, metavar="Q",
                   help="constant QP, lower = better and larger (default 22 for Full HD and smaller, "
                        "27 for 4K)")
    g.add_argument("--amf-rc", choices=["cqp", "vbr", "qvbr"], default="cqp",
                   help="rate control: cqp (default, --amf-q), vbr (target --amf-bitrate, with VBAQ), "
                        "qvbr (not supported by all GPUs)")
    g.add_argument("--amf-bitrate", type=int, default=4000, metavar="KBIT", help="target for --amf-rc vbr")
    g.add_argument("--ffwin", metavar="EXE", help="the Windows ffmpeg.exe when running in WSL "
                                                  "(default: found automatically)")
    g.add_argument("--amf-extra", default="", metavar="OPTS", help="extra ffmpeg options for hevc_amf")
    g = cv.add_argument_group("VA-API (--encoder vaapi, native Linux)")
    g.add_argument("--vaapi-q", default=None, metavar="Q",
                   help="constant QP (default 22 for Full HD and smaller, 27 for 4K)")
    g.add_argument("--vaapi-device", default="/dev/dri/renderD128", metavar="DEV",
                   help="render device (default /dev/dri/renderD128)")
    g = cv.add_argument_group("audio")
    g.add_argument("--stretch", action="store_true",
                   help="slow down with pitch preserved: the broadcaster pitch-corrected the 25p audio")
    g.add_argument("--no-stretch", action="store_true",
                   help="slow down by resampling, pitch goes down to the original: the broadcaster "
                        "sped up without correction (artifact-free)")
    g.add_argument("--stretch-method", choices=["auto", "r3", "r2", "atempo"], default="auto",
                   help="for --stretch: auto = Rubber Band R3 if available, else atempo")
    g = cv.add_argument_group("test clips and quality")
    g.add_argument("--start", type=float, default=0, metavar="SEC",
                   help="convert from this input second on (subtitles/chapters are left out)")
    g.add_argument("--duration", type=float, default=0, metavar="SEC", help="convert only this many input seconds")
    g.add_argument("--vmaf", action="store_true",
                   help="measure VMAF against the original, with an assessment and a suggestion for "
                        "the quality setting: inside the encode run if the encoding ffmpeg (>= 7.1) "
                        "has libvmaf, else in a separate run afterwards")
    g.add_argument("--vmaf-subsample", type=int, default=5, metavar="N",
                   help="score every N-th frame (default 5; 1 = all, slower)")
    add_tools(cv)

    # ---- pitchcheck
    pc = sub.add_parser("pitchcheck", formatter_class=RF,
                        help="was the audio pitch-corrected?",
                        usage=f"{me} pitchcheck FILE [--track N]",
                        description=f"""\
Find out whether the broadcaster corrected the pitch when speeding the 24fps
production up to 25p. Film and series music is tuned to the A = 440 Hz
semitone grid; an uncorrected speed-up shifts every note by +71 cents (4%).
Sustained tones in 24 stretches of 15 s are measured against that grid.

  result "ORIGINAL PITCH"        -> convert with --stretch (pitch kept)
  result "UNCORRECTED SPEED-UP"  -> convert with --no-stretch (resampling
                                    brings the pitch back to the original)
  result "unclear"               -> too little music; decide by listening
                                    (exit code 3)

convert runs this automatically on audio track 0 when neither --stretch nor
--no-stretch is given.

examples:
  {me} pitchcheck ep.mkv
  {me} pitchcheck ep.mkv --track 1         the second audio track""")
    pc.add_argument("input", metavar="FILE")
    pc.add_argument("--track", type=int, default=0, metavar="N", help="audio track number (default 0)")
    add_tools(pc)

    # ---- vmafcheck
    vc = sub.add_parser("vmafcheck", formatter_class=RF,
                        help="VMAF quality of existing outputs",
                        usage=f"{me} vmafcheck FILE [-o OUT] [options]",
                        description=f"""\
Measure the quality of converted outputs against the original FILE with
VMAF (frame by frame against the original's kept frames; 4K model for
sources >= 2560 px wide). Without -o every existing FILE.24p.*.mkv is
measured and, if there are several, compared in a table (size, mean, min,
worst 1%%, 5%% percentile). Per-frame values go to OUT.vmaf.json.
Each result gets an assessment (more than needed / transparent / slight
losses in hard scenes / visible losses likely) and, for outputs named by
convert, a suggestion for the quality setting. Reference points: VMAF 95 is
on average indistinguishable from the source, 93 the usual "good enough"
target, differences below ~2 points are not visible, ~6 points is just
noticeable.
Needs an ffmpeg with libvmaf.

examples:
  {me} vmafcheck ep.mkv
  {me} vmafcheck ep.mkv -o ep.24p.amfq27.mkv
  {me} vmafcheck ep.mkv --start 900 --duration 187.5 -o clip.mkv   a test clip""")
    vc.add_argument("input", metavar="FILE", help="the original 50fps file")
    vc.add_argument("-o", "--output", metavar="OUT", help="measure only this output")
    vc.add_argument("--vmaf-subsample", type=int, default=5, metavar="N",
                    help="score every N-th frame (default 5; 1 = all, slower)")
    vc.add_argument("--start", type=float, default=0, metavar="SEC",
                    help="the output is a test clip starting at this second of FILE")
    vc.add_argument("--duration", type=float, default=0, metavar="SEC",
                    help="compare only this many seconds of the output")
    add_tools(vc)

    # ---- selfupdate
    su = sub.add_parser("selfupdate", formatter_class=RF, help="update this script from GitHub",
                        usage=f"{me} selfupdate [--yes]",
                        description=f"""\
Compare with the version on GitHub ({UPDATE_URL}),
show what changed, ask, keep the current file as NAME.v<version> and
replace it.

examples:
  {me} selfupdate
  {me} selfupdate --yes""")
    su.add_argument("--yes", action="store_true", help="do not ask")

    if len(sys.argv) == 1:
        ap.print_help()
        return 2
    args = ap.parse_args()
    # options of other commands keep their defaults (shared code reads them)
    for k, v in vars(cv.parse_args(["x"])).items():
        if not hasattr(args, k):
            setattr(args, k, v)

    if args.command is None:
        ap.print_help()
        return 2
    if args.command == "selfupdate":
        return selfupdate(args.yes)
    if not args.input:
        sys.exit(f"error: {args.command} needs an input file")
    if not os.path.isfile(args.input):
        sys.exit(f"error: {args.input}: no such file")
    if args.stretch and args.no_stretch:
        sys.exit("error: --stretch and --no-stretch exclude each other")
    if args.command == "convert":
        TEE.start()
        print(f"mkv50to24.py version {VERSION} {time.strftime('%Y-%m-%d %H:%M:%S')}: "
              + " ".join(sys.argv[1:]))

    mkvmerge = find_tools(args)
    check_ffmpeg(FF, "ffmpeg", args.ok, args.encoder == "amf")

    dst = args.output or os.path.splitext(args.input)[0] + f".24p.{out_tag(args)}.mkv"
    if args.command == "convert" and os.path.realpath(dst) == os.path.realpath(args.input):
        sys.exit("error: output would overwrite the input")
    if args.command == "pitchcheck":
        res, _, _ = pitch_check(args.input, args.track)
        return 0 if res != "unclear" else 3
    if args.command == "vmafcheck":
        return vmafcheck(args, dst)

    # convert: decide how to slow the audio down
    if args.stretch:
        audio_mode = "stretch"
    elif args.no_stretch:
        audio_mode = "resample"
    elif not any(x["codec_type"] == "audio" for x in probe(args.input)[0]):
        audio_mode = "stretch"
    else:
        res, mean, _ = pitch_check(args.input, 0, verbose=False)
        if res == "unclear":
            print(f"\nconvert stopped: pitchcheck cannot tell whether the audio was pitch-corrected.\n"
                  f"  Listen to the source and choose:\n"
                  f"    --stretch     voices/music sound natural (pitch-corrected broadcast)\n"
                  f"    --no-stretch  they sound slightly high/fast (uncorrected speed-up)\n"
                  f"  Details: {os.path.basename(sys.argv[0])} pitchcheck {args.input}", file=sys.stderr)
            return 3
        audio_mode = "stretch" if res == "corrected" else "resample"
    vtmp, atmp = dst + ".tmp-v.mkv", dst + ".tmp-a.mkv"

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
    ten = "10" in v.get("pix_fmt", "") or "12" in v.get("pix_fmt", "")
    if args.encoder == "auto":
        args.encoder, why = auto_encoder(args, v, ten)
        print(f"encoder: auto -> {args.encoder} ({why})")
    gpu_q = "22" if v["width"] < 2560 else "27"        # GPU QP default by resolution
    if args.crf is None:                               # x265 CRF default by resolution
        args.crf = "21" if v["width"] <= 1920 and v["height"] <= 1088 else "27"
    if args.amf_q is None:
        args.amf_q = gpu_q
    if args.vaapi_q is None:
        args.vaapi_q = gpu_q
    if not args.output:
        dst = os.path.splitext(args.input)[0] + f".24p.{out_tag(args)}.mkv"
    vtmp, atmp = os.path.abspath(dst + ".tmp-v.mkv"), os.path.abspath(dst + ".tmp-a.mkv")
    TEE.to_file(os.path.splitext(dst)[0] + ".log")
    vin = os.path.abspath(args.input)
    if args.encoder == "x265" and "libx265" not in encoders:
        guidance(f"error: {FF} has no libx265 encoder.")
        sys.exit(2)
    if audio_mode == "stretch":
        tempo, tempo_name = stretch_filter(args.stretch_method, filters)
        tempo_name = f"tempo 0.96 via {tempo_name}, pitch kept (--stretch)"
    else:
        tempo, tempo_name = None, "resampling x24/25, pitch down to the original (--no-stretch)"
    pix = "yuv420p10le" if ten else "yuv420p"

    print(f"{args.input}: {v['codec_name']} {v['width']}x{v['height']} {v.get('pix_fmt')} {fps:g} fps, "
          f"{float(fmt.get('duration', 0)) / 60:.1f} min; {len(auds)} audio, {len(subs)} subtitle tracks")
    seek = ["-ss", str(args.start)] if args.start else []
    dur = ["-t", str(args.duration)] if args.duration else []
    vcwd = None
    if args.encoder == "amf":
        if IS_WIN:                                # native Windows: the ffmpeg in use is ffmpeg.exe
            ffwin, inp, vout = FF, vin, vtmp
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
                vcwd = td                     # writable for the Windows program (vmaf.json)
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
               ["-i", vin, "-map", f"0:{v['index']}", "-an", "-sn", "-dn", "-map_chapters", "-1",
                "-filter:v", f"{VF_24P},{upload}", "-enc_time_base:v", "demux"] + va + [vtmp]
    else:
        xp = x265_params(v, args)
        print(f"video : keep every 2nd frame, x25/24 -> 24 fps, x265 {args.preset} {pix}")
        print(f"        x265-params {xp}")
        vcmd = [FF, "-hide_banner", "-v", "warning", "-stats", "-nostdin", "-y"] + seek + dur + \
               ["-i", vin, "-map", f"0:{v['index']}", "-an", "-sn", "-dn", "-map_chapters", "-1",
                "-filter:v", VF_24P, "-enc_time_base:v", "demux",
                "-c:v", "libx265", "-preset", args.preset, "-pix_fmt", pix, "-x265-params", xp, vtmp]
    # VMAF inside the encode run, if the encoding ffmpeg can do it
    vmaf_inline = None
    if args.vmaf:
        enc_ff = vcmd[0]
        if enc_ff != FF:                               # Windows ffmpeg.exe from WSL
            can = vcwd not in (None, "/mnt/c") and inline_vmaf_ok(enc_ff, vcwd)
        else:
            vcwd = tempfile.mkdtemp(prefix="mkv50to24.")
            can = inline_vmaf_ok(enc_ff, vcwd)
        if can:
            extra, model = inline_vmaf_args(v["width"], v["index"], args.vmaf_subsample, os.cpu_count() or 4)
            vcmd += extra
            vmaf_inline = os.path.join(vcwd, "vmaf.json")
            print(f"quality: VMAF ({model}, every {args.vmaf_subsample}. frame) measured inside the encode run")
            print("note: a single '[hevc] VPS 0 does not exist' at the start of the encode is harmless "
                  "(first packet before the headers)")
        else:
            print("quality: VMAF in a separate run after the encode (encoding ffmpeg has no libvmaf "
                  "or is older than 7.1)")
    print(f"audio : {tempo_name}")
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
        mm += ["-D", "-A", "--no-buttons", "--sync", "-1:0,25/24"]
        if has_chapters(args.input):
            mm += ["--chapter-sync", "0,25/24"]
        else:
            print("note: source has no chapters - nothing to stretch")
        mm += [args.input]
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
    vmaf_log = None
    if vmaf_inline and os.path.exists(vmaf_inline):
        vmaf_log = dst + ".vmaf.json"
        shutil.move(vmaf_inline, vmaf_log)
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
    if vmaf_log:
        print(f"\nVMAF (measured during the encode) -> {vmaf_log}")
        vmaf_report(vmaf_log, args.vmaf_subsample, tv, setting_of(args))
    elif args.vmaf:
        if vmaf_inline:
            print("note: the in-run VMAF log is missing - measuring separately")
        vmaf_eval(args.input, dst, v["width"], args.duration * 25 / 24 if args.duration else 0,
                  args.vmaf_subsample, os.cpu_count() or 4, args.start, setting_of(args))
    return 0


if __name__ == "__main__":
    sys.exit(main())

# ============================================================================
# PROMPTS TO REPRODUCE THIS SCRIPT (version 11)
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
#   with PAL speed-up) back to 24p at the original speed, output MKV.
#   The first parameter is always a command: convert (the conversion),
#   pitchcheck, vmafcheck, selfupdate (argparse sub-parsers; options follow
#   the command); a file name given first gets an error with a hint
#   "mkv50to24.py convert <file>". Help: "mkv50to24.py -h" explains every
#   command in a few lines with examples; "mkv50to24.py COMMAND -h" gives a
#   longer description, examples and the options grouped (output, video
#   encoder, x265, AMD GPU, VA-API, audio, test clips and quality, tools).
#   - video: keep every 2nd frame with framestep=2 (keeps original
#     timestamps and sets the rate for the encoder), then
#     setpts=PTS*25/24,fps=24 and -enc_time_base:v demux, so the timing and
#     audio sync stay exact (do not use setpts=N/(25*TB) or -r, they lose a
#     non-zero start time or round it). Refuse input that is not ~50 fps.
#   - audio: every track slowed down by 24/25 to the new length, either
#     --no-stretch: plain resampling (asetrate=<rate>*24/25,aresample=<rate>
#     per track), which also lowers the pitch to the original - right when
#     the broadcaster sped up without pitch correction, and artifact-free;
#     or --stretch: pitch preserved (prompt 3). Without either option,
#     convert first runs pitchcheck (prompt 7) on audio track 0 and applies
#     its result to all tracks; if it is unclear, convert stops (exit 3) and
#     asks for --stretch or --no-stretch. Re-encode with the same codec,
#     channel count/layout, sample rate and bitrate as the source (bitrate from ffprobe bit_rate, MKV BPS tags,
#     else measured from the first 10 minutes of packets; AC3 max 640k,
#     E-AC3 max 1536k, FLAC lossless, unencodable codecs like DTS/TrueHD ->
#     E-AC3 with a note).
#   - Audio and video are encoded in two separate ffmpeg runs into temporary
#     MKVs; mkvmerge then combines them with the original's subtitles,
#     chapters, attachments and tags, all stretched by 25/24
#     (--sync -1:0,25/24 on the original with -D -A, and --chapter-sync
#     0,25/24 only if ffprobe finds chapters - otherwise print a note, since
#     mkvmerge warns "track with the ID -2 not found" for chapter-less files);
#     mkvmerge exit code 1 = warnings only. Temp files removed.
#   - Report at the end: total time, video encode time and fps, output and
#     input size, video size and Mbit/s (from the output's video packets),
#     input vs output duration (from the video frame count / 24) with the
#     expected ratio 25/24.
#   - Never overwrite the input. -n/--dry-run prints the analysis and the
#     exact ffmpeg/mkvmerge commands. A missing or unreadable input file
#     gives a one-line error, not a traceback.
#   - convert copies everything shown on stdout/stderr, including the output
#     of the ffmpeg/mkvmerge child processes, into <output without .mkv>.log:
#     redirect file descriptors 1 and 2 into pipes, one thread per pipe
#     writes to the terminal and, line by line, to the log (ffmpeg progress
#     lines overwritten with \r only in their final form); keep lines in
#     memory until the output name is known; restore the descriptors at exit.
#
# Prompt 2 (video encoders):
#   --encoder auto (default for convert): on Windows or in WSL use amf if a
#   Windows ffmpeg.exe is found, is >= 9.1 (or --ok), lists hevc_amf and a
#   3-frame testsrc2 encode at the source's size/format with CQP 25/27
#   works; otherwise (and always on native Linux) x265. Print
#   "encoder: auto -> <enc> (<reason>)" and name the output after the
#   encoder actually used.
#   --encoder x265: libx265, --preset fast, --crf default 21 for sources up
#   to 1920x1088 and 27 above (from VMAF tests), no VBV cap by
#   default (--maxrate/--bufsize optional: a broadcaster's streaming cap like
#   4.5 Mbit/s starves hard scenes when re-encoding), keyint 96, min-keyint
#   24, open-gop 0, 10-bit output for 10-bit sources, colour primaries /
#   transfer / matrix / range and HDR10 mastering-display and max-cll taken
#   from ffprobe into x265-params, --x265-params for extras.
#   --encoder amf: AMD GPU via hevc_amf of a Windows ffmpeg.exe, natively on
#   Windows or from WSL2. Rate control --amf-rc cqp (default; --amf-q Q ->
#   qp_i q-2, qp_p q, qp_b q+2; default Q 22 for sources narrower than
#   2560 px, i.e. Full HD and smaller, 27 for 4K - same defaults for
#   --vaapi-q), vbr (vbr_peak, --amf-bitrate kbit/s, peak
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
#   --stretch-method auto|r3|r2|atempo selects it for --stretch.
#
# Prompt 4 (quality check and test clips):
#   --start S / --duration D limit the conversion to that stretch of the
#   input (-ss and -t as input options; subtitles/chapters left out with
#   --start). --vmaf after converting, and the command vmafcheck for
#   existing outputs (-o, or else every <input>.24p.*.mkv except temp
#   files, with a comparison table of size, mean, min, 1% low and 5% when
#   there are several): libvmaf of the output against the original's kept
#   frames:
#   [0]settb=1/24,setpts=N[d];[1]framestep=2,settb=1/24,setpts=N[r];
#   libvmaf with model vmaf_4k_v0.6.1 for >= 2560 px wide else vmaf_v0.6.1,
#   n_subsample (--vmaf-subsample 5), shortest=1, JSON log written as plain
#   "vmaf.json" in a temp dir used as cwd (paths in filter graphs break on
#   ':' and '\'), then moved to <output>.vmaf.json. Print mean, min, 1% low
#   (mean of the worst 1%), 5% percentile and the 5 worst frames with
#   output time. Skip with a note if ffmpeg has no libvmaf.
#   convert --vmaf measures inside the encode run when the encoding ffmpeg
#   (for AMF the Windows ffmpeg.exe) is >= 7.1 and has libvmaf: append to
#   the encode command "-dec 0:0 -filter_complex [0:<v>]framestep=2,
#   settb=1/24,setpts=N[r];[dec:0]settb=1/24,setpts=N[d];[d][r]libvmaf=...
#   log_path=vmaf.json[vmaf] -map [vmaf] -f null -" (the label matters:
#   an unlabelled complex-graph output would be attached to the first
#   output file, the video encode) with a writable temp dir as cwd (for the
#   Windows program its %TEMP%) and absolute input/output paths; otherwise
#   measure in a separate run afterwards. For that in-run decoder the encoder
#   repeats VPS/SPS/PPS in the stream (hevc_amf -header_insertion_mode idr,
#   x265 repeat-headers=1); a single "VPS 0 does not exist" from the
#   loopback decoder at the start is harmless (print a note saying so).
#   Every VMAF result gets an assessment and a suggestion: references
#   (streaming industry): 95 ~ indistinguishable from the source, 93 ~
#   "good enough", < 2 points not visible, ~6 points just noticeable.
#   mean >= 97 and worst-1% >= 95: more than needed, suggest a 2 steps
#   cheaper setting; mean >= 95 and worst-1% >= 93: transparent, keep;
#   mean >= 95: mostly transparent, suggest 2 steps better; mean >= 93:
#   good enough, not transparent, suggest 2 better; else visible losses
#   likely, suggest 3 better. Steps: --crf/--amf-q/--vaapi-q +-2 (lower =
#   better), --amf-bitrate x1.25. Note isolated outliers (min < worst-1% -
#   5) and that VMAF is lenient with banding and grain on HDR. vmafcheck
#   takes the setting from the output name (.24p.amfq22.mkv etc.).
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
#   version. Add the command "selfupdate [--yes]" and --version: fetch
#   https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/
#   mkv50to24.py (plain raw URL, no GitHub API), compare VERSION, show the
#   changelog entries of newer versions, check that the file compiles, ask
#   (or --yes; no terminal -> refuse), keep the old file as <name>.v<N> and
#   replace atomically.
#
# Prompt 7 (pitchcheck):
#   Command pitchcheck <file> [--track N] (and the automatic check in
#   convert): decide whether the 25p audio was pitch-corrected. Film/series
#   music is tuned to the A440 semitone grid (orchestras +8..+12 cents); an
#   uncorrected 25/24 speed-up moves every note +70.7 cents (= -29.3 mod
#   100). Decode 24 stretches of 15 s spread over the track with ffmpeg to
#   mono s16le at 11025 Hz; Hann-windowed FFT of 8192 (hop 4096; numpy if
#   available, else a pure-Python radix-2 FFT); spectral peaks 110..1800 Hz
#   above 8% of the frame maximum and 6x the median (noise floor), frame
#   maximum >= 8x floor, parabolic interpolation on log magnitude; keep
#   only sustained tones (a peak within 8 cents in the previous window);
#   deviation of each from the nearest A440 semitone in cents, weighted by
#   log(peak/floor); weighted circular mean (period 100 cents) and
#   concentration R. Fewer than 50 tones or R < 0.08 -> unclear; mean in
#   -12..+20 -> corrected (--stretch); -42..-17 -> uncorrected
#   (--no-stretch); else unclear. Print the result line; the command also
#   prints a 10-cent histogram with marks at -29, 0, +8..12, the per-stretch
#   means with clear tuning, where the music would sit after resampling,
#   and mains hum at 50/52.1/60/62.5 Hz (60 -> 62.5 or 50 -> 52.1 Hz would
#   indicate an uncorrected speed-up). Exit 3 if unclear.
# ============================================================================
