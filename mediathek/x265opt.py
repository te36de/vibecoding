#!/usr/bin/env python3
# ============================================================================
# x265opt.py -- CHANGELOG
# ----------------------------------------------------------------------------
# Version 10
#   - Interlaced sources: detected with ffmpeg's idet filter on three 10 s
#     pieces of the input (at 30/50/70%), cross-checked with ffprobe's
#     field_order; interlaced only if one field order clearly dominates
#     (>= 4x the other). Progressive content in an interlaced stream (e.g. a 25p
#     film broadcast as 1080i/576i) counts as progressive. --interlaced
#     auto|tff|bff|no overrides the detection.
#   - x264 encodes interlaced sources as interlaced (x264 tff=1 / bff=1,
#     MBAFF, with -field_order tt/bb), in search and encode, so the CRF
#     search finds the ideal parameters for that case. x265/AV1 encode the
#     woven frames progressively (a warning says so: combing is kept).
#     A 50 fps rate is never treated as doubled 25p when interlaced.
#     VMAF compares the woven frames. x264 search caches of interlaced
#     sources get their own key (il).
#
# Version 9
#   - Search result: "est. full size" now = other tracks unchanged + video
#     scaled by the segment ratio (as encode produces it). Before, the whole
#     input incl. audio/subtitles was scaled, which underestimated files
#     with big audio tracks. Original video size from the track's
#     NUMBER_OF_BYTES / BPS tag (mkvmerge, MakeMKV), else from the segment
#     bit rate; printed with the other tracks' size. New column "video"
#     with the estimated video-only size.
#
# Version 8
#   - encode: fixed the stream specifiers of -c and -filter (were written
#     as -c:v:v:K, which newer ffmpeg rejects with "Stream type specified
#     multiple times").
#   - encode: --start S / --duration S to encode only a piece (e.g. to
#     test codec, Dolby Vision or settings quickly).
#   - encode: SVT-AV1's info banner suppressed (SVT_LOG=2, warnings only,
#     unless SVT_LOG is set).
#
# Version 7
#   - Dolby Vision: a source with a DOVI configuration record is encoded
#     with -dolbyvision 1 (x265/x265-10: single layer, profile 8.1 from an
#     HDR10-compatible source incl. profile 7, whose enhancement layer is
#     dropped - no loss for MEL; AV1: profile 10.x), in search and encode.
#     x265 needs VBV for DV (HRD): vbv-maxrate=vbv-bufsize=40000 above
#     1080p, 20000 up to 1080p, unless --x265-params sets vbv-maxrate.
#     Notes for profile 7 (EL dropped), profile 5 (no HDR10 fallback),
#     x264 (cannot carry DV) and ffmpeg without the dolbyvision option.
#     --dv off drops Dolby Vision (-dolbyvision 0, HDR10/base layer only).
#     Search caches of DV sources get their own key (dv) as the VBV cap
#     changes the encodes.
#
# Version 6
#   - Command "encode INPUT": re-encode a whole file into MKV, the (first
#     real) video track with --codec x265 (default) / x265-10 / x264 / av1,
#     --preset and --crf (defaults: x265 fast with CRF 21 up to 1080p and
#     27 above; x264 fast 19/24; AV1 preset 6, 30/35), the same encoder
#     settings as the search (keyint 4 s, colour/HDR signalling, 10 bit
#     rules), 50 fps -> 25 fps with framestep=2 unless --keep-fps. All
#     other tracks (audio, subtitles, attachments, cover art, chapters,
#     metadata) are copied unchanged; data tracks are dropped and mov_text
#     subtitles become SRT (MKV cannot hold them). Output <input>.CODEC.mkv
#     or -o, written as .part and renamed; --force to overwrite; --check
#     runs compare on the result.
#   - Help: x265opt.py -h lists all commands with their parameters
#     (usage lines); COMMAND -h shows one command; "help" shows all.
#     "search" may be given explicitly as the command name.
#
# Version 5
#   - --codec x265-10: x265 in 10 bit (Main10) also for 8-bit sources, e.g.
#     --codec x265,x265-10,av1 to compare 8-bit HEVC, 10-bit HEVC and AV1.
#     Same presets, CRF range and --x265-params as x265; VMAF in 10 bit
#     like AV1; own cache <input>.x265opt.x265-10.json. Checks that the
#     libx265 build can encode yuv420p10le.
#
# Version 4
#   - --codec av1: AV1 with SVT-AV1 (libsvtav1, software encoder; never a
#     hardware encoder), also in a list such as x264,x265,av1. Always
#     10-bit (yuv420p10le), keyint 4 s via -g, colour via ffmpeg's colour
#     options. Own presets --av1-presets (SVT numbers 0..13, default
#     8,6,4) and CRF range --av1-crf-min/--av1-crf-max (default 20..50);
#     --av1-params passes -svtav1-params. Cache <input>.x265opt.av1.json.
#   - VMAF: when the encode has more bits than the source (10-bit AV1 of
#     an 8-bit source), both sides are converted to yuv420p10le first
#     (exact for the 8-bit reference).
#   - --presets / --crf-min / --crf-max now apply to x264 and x265 only.
#
# Version 3
#   - Command "compare ORIGINAL CONVERTED": VMAF evaluation of a conversion
#     made elsewhere, no encoding. Same segments (positions from the
#     original's runtime), VMAF model and pooled statistics (mean, 1% low,
#     min) and the same pass/fail target. The converted file is scaled to
#     the original's size (bicubic) if it differs; a lower frame rate is
#     matched on the reference (framestep=2 for exactly half, else fps=).
#     Accurate seeking in both files, --offset for a converted file that
#     starts earlier/later. Size: whole files and video bit rates; a
#     warning if the runtimes differ (cut or speed change) or the score
#     is so low that the files are probably not aligned.
#
# Version 2
#   - --codec x265|x264|x264,x265: run the same CRF search with x264
#     (libx264) instead of, or in addition to, x265. Same presets, keyint,
#     framestep and VMAF target; colour signalling via ffmpeg's colour
#     options (no HDR10 mastering metadata for x264). --x264-params adds
#     extra x264 parameters. Each codec has its own cache file (x265 keeps
#     <input>.x265opt.json, x264 uses <input>.x265opt.x264.json), so runs
#     of one codec do not discard the other's results. The final table has
#     a codec column and lists all codecs of the run.
#
# Version 1
#   - First version. Finds, per x265 preset (veryfast..slow), the highest
#     CRF whose re-encode is still visually indistinguishable from the
#     original (VMAF mean >= 95 and 1% low > 90 over 4 one-minute segments
#     at 20/40/60/80% of the runtime). 50 fps input is re-encoded at 25 fps
#     with framestep=2. Final table: CRF, VMAF, size vs. the original's
#     same segments, encode speed (content time / encode time).
#   - Results are cached in <input>.x265opt.json, so an interrupted run
#     continues where it stopped. Command selfupdate.
# ============================================================================
"""
x265opt.py - find the best x265 / x264 / AV1 settings for re-encoding a video,
evaluate a conversion with VMAF, and re-encode a file with chosen settings.

Commands (x265opt.py COMMAND -h for all options of one command):
  [search]    find, per codec and preset, the highest CRF that stays
              indistinguishable by VMAF (default command)
  encode      re-encode a file into MKV: video with the chosen codec, all
              other tracks copied unchanged
  compare     VMAF of an existing conversion against its original
  selfupdate  update this script from GitHub
  help        the full help of all commands

Needs ffmpeg/ffprobe with libx265 (and/or libx264, libsvtav1) and libvmaf
(looked for in /usr/local/ffmpeg/bin, then PATH); Python standard library only.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

VERSION = 10

DETAILS = """how the search works:
  codecs    x265 (default), x265-10 (x265 in 10 bit also for 8-bit sources),
            x264, av1 (SVT-AV1, software, always 10 bit, numeric presets);
            a list such as x264,x265,x265-10,av1 compares them in one table
  target    VMAF mean >= 95 and 1% low (average of the worst 1% of frames)
            > 90: "indistinguishable"
  segments  4 x 1 min at 20/40/60/80% of the runtime (avoids titles and
            credits), copied from the original without re-encoding; they
            are both the encode source and the VMAF reference
  50 fps    re-encoded at 25 fps with framestep=2 (doubled 25p), VMAF
            against the same kept frames; other rates are kept
  search    binary search over integer CRF (x264/x265 16..34, AV1 20..50)
            for the first preset, then stepping from the previous result
  VMAF      vmaf_v0.6.1, 4K model from 2560 px wide; every frame; 10-bit
            encodes of 8-bit sources compared in 10 bit
  size      re-encoded bytes vs. the original's bytes of the same segments
  speed     content time / encode wall time (1 min encoded in 1 min = 1.0)
  cache     <input>.x265opt.json (other codecs: <input>.x265opt.CODEC.json),
            an interrupted run continues (--fresh ignores it); full log of
            every trial in <input>.x265opt.log"""

# encode defaults: preset, CRF up to 1080p, CRF above 1080p
ENC_DEFAULTS = {"x265": ("fast", 21, 27), "x265-10": ("fast", 21, 27),
                "x264": ("fast", 19, 24), "av1": ("6", 30, 35)}
UPDATE_URL = "https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/x265opt.py"
CODECS = {"x265": "libx265", "x265-10": "libx265", "x264": "libx264", "av1": "libsvtav1"}
PARAMS_OF = {"x265": "x265_params", "x265-10": "x265_params", "x264": "x264_params",
             "av1": "av1_params"}
TEN_BIT = ("x265-10", "av1")          # always encoded in 10 bit
AV1_PRESETS = ["8", "6", "4"]
PRESETS = ["veryfast", "faster", "fast", "medium", "slow"]
ALL_PRESETS = ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium",
               "slow", "slower", "veryslow", "placebo"]

FF = FP = None
LOG = None

# ffprobe colour names -> x265
PRIM = {"bt709": "bt709", "bt2020": "bt2020", "bt470bg": "bt470bg", "smpte170m": "smpte170m"}
TRC = {"bt709": "bt709", "arib-std-b67": "arib-std-b67", "smpte2084": "smpte2084",
       "bt2020-10": "bt2020-10", "smpte170m": "smpte170m", "bt470bg": "bt470bg"}
MAT = {"bt709": "bt709", "bt2020nc": "bt2020nc", "bt470bg": "bt470bg", "smpte170m": "smpte170m"}


def out(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", **kw).stdout


def log(msg="", end="\n"):
    print(msg, end=end, flush=True)
    if LOG and end == "\n":
        LOG.write(msg + "\n")
        LOG.flush()


def exe(dirname, name):
    for n in (name, name + ".exe"):
        p = os.path.join(dirname, n)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def find_tools(arg, codecs, need_vmaf=True):
    global FF, FP
    d = arg or "/usr/local/ffmpeg/bin"
    FF = exe(d, "ffmpeg") or shutil.which("ffmpeg")
    FP = exe(d, "ffprobe") or shutil.which("ffprobe")
    if not FF or not FP:
        sys.exit("error: ffmpeg/ffprobe not found (looked in %s and PATH)" % d)
    if need_vmaf and " libvmaf " not in out([FF, "-hide_banner", "-filters"]):
        sys.exit(f"error: {FF} has no libvmaf filter (static builds from "
                 "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases have it; "
                 "Gentoo: USE=vmaf for media-video/ffmpeg)")
    encs = out([FF, "-hide_banner", "-encoders"])
    for c in codecs:
        if CODECS[c] not in encs:
            sys.exit(f"error: {FF} has no {CODECS[c]} encoder")
    if "x265-10" in codecs and "yuv420p10le" not in out(
            [FF, "-hide_banner", "-h", "encoder=libx265"]):
        sys.exit(f"error: {FF}'s libx265 cannot encode 10 bit (needs a 10-bit or multilib x265)")


# ---------------------------------------------------------------- interlace

def detect_interlace(inp, v, dur, mode="auto"):
    """-> ("tff" | "bff" | None, description)"""
    fo = v.get("field_order") or "unknown"
    probe_il = {"tt": "tff", "tb": "tff", "bb": "bff", "bt": "bff"}.get(fo)
    if mode in ("tff", "bff"):
        return mode, f"interlaced {mode.upper()} (--interlaced {mode}; ffprobe field_order {fo})"
    if mode == "no":
        return None, f"progressive (--interlaced no; ffprobe field_order {fo})"
    tff = bff = prog = und = 0
    for frac in (0.3, 0.5, 0.7):
        st = max(0.0, dur * frac - 5)
        r = subprocess.run([FF, "-hide_banner", "-nostats", "-v", "info", "-nostdin",
                            "-ss", f"{st:.3f}", "-t", "10", "-i", inp, "-map", f"0:{v['index']}",
                            "-vf", "idet", "-an", "-sn", "-dn", "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace")
        m = re.findall(r"Multi frame detection:\s*TFF:\s*(\d+)\s*BFF:\s*(\d+)\s*"
                       r"Progressive:\s*(\d+)\s*Undetermined:\s*(\d+)", r.stderr)
        if m:
            a, b, c, d = map(int, m[-1])
            tff, bff, prog, und = tff + a, bff + b, prog + c, und + d
    counts = f"idet TFF {tff} BFF {bff} progressive {prog} undetermined {und}"
    if tff + bff + prog == 0:
        if probe_il:
            return probe_il, f"interlaced {probe_il.upper()} (ffprobe field_order {fo}; idet gave no result)"
        return None, f"progressive (ffprobe field_order {fo}; idet gave no result)"
    hi, lo = max(tff, bff), min(tff, bff)
    # real interlacing: one field order clearly dominates; motion in progressive content
    # makes idet report TFF and BFF in similar numbers
    if hi > prog and hi >= 4 * lo:
        il = "tff" if tff >= bff else "bff"
        warn = "" if not probe_il or probe_il == il else f"; NOTE: stream flags say {probe_il.upper()}"
        return il, f"interlaced {il.upper()} ({counts}; ffprobe field_order {fo}{warn})"
    what = ("progressive content in an interlaced stream, encoded as progressive"
            if probe_il else "progressive")
    if hi > prog:
        what += " (idet saw combing but no consistent field order: motion, not interlacing)"
    return None, f"{what} ({counts}; ffprobe field_order {fo})"


def il_note(il, codec):
    if il and codec != "x264":
        return (f"{codec}: interlaced source encoded as progressive frames (fields woven, "
                "combing kept, less efficient) - use x264 for interlaced encoding")
    if il:
        return f"x264: interlaced encoding ({il}=1, MBAFF), field order {il.upper()}"
    return ""


# ---------------------------------------------------------------- Dolby Vision

DV_CODECS = ("x265", "x265-10", "av1")
_DV_OK = {}


def dovi(v):
    """DOVI configuration record of a probed video stream, or None"""
    for sd in v.get("side_data_list", []):
        if sd.get("side_data_type") == "DOVI configuration record":
            g = lambda k: int(sd.get(k) or 0)
            return {"profile": g("dv_profile"), "level": g("dv_level"),
                    "compat": g("dv_bl_signal_compatibility_id"),
                    "el": g("el_present_flag"), "rpu": g("rpu_present_flag")}
    return None


def dv_supported(codec):
    """does this ffmpeg's encoder have the dolbyvision option (ffmpeg >= 7.0)?"""
    enc = CODECS[codec]
    if enc not in _DV_OK:
        _DV_OK[enc] = "dolbyvision" in out([FF, "-hide_banner", "-h", f"encoder={enc}"])
    return _DV_OK[enc]


def dv_setup(v, codec, mode, x265_extra=""):
    """-> (active, encoder options without stream specifier, extra x265 params, notes)"""
    d = dovi(v)
    if not d:
        return False, [], "", []
    src = f"Dolby Vision profile {d['profile']}.{d['compat']}" + (" with EL" if d["el"] else "")
    notes = []
    if d["profile"] == 5:
        notes.append("profile 5 has no HDR10 fallback: without its RPU the colours are wrong; "
                     "the result only plays correctly on Dolby Vision devices")
    if mode == "off" or codec not in DV_CODECS:
        why = "--dv off" if mode == "off" else f"{codec} cannot carry Dolby Vision"
        notes.insert(0, f"source: {src}; {why}: Dolby Vision dropped, base layer "
                        f"{'(HDR10)' if d['compat'] in (1, 6) else ''} only")
        return False, (["-dolbyvision", "0"] if codec in DV_CODECS and dv_supported(codec) else []), "", notes
    if not dv_supported(codec):
        notes.insert(0, f"source: {src}; this ffmpeg has no -dolbyvision option for {CODECS[codec]} "
                        "(needs ffmpeg 7.0 or newer): Dolby Vision dropped")
        return False, [], "", notes
    tgt = "AV1 profile 10" if codec == "av1" else (
        "profile 5" if d["profile"] == 5 else "profile 8.1" if d["compat"] in (1, 6) else
        "single-layer profile")
    notes.insert(0, f"source: {src} -> encoded as Dolby Vision {tgt} (RPU carried over)")
    if d["el"]:
        notes.append("enhancement layer dropped: no loss for MEL; a FEL loses its extra detail "
                     "(check: makemkvcon --noscan info FILE | grep dvhe)")
    xp = ""
    if codec != "av1" and "vbv-maxrate" not in (x265_extra or ""):
        r = 40000 if int(v.get("width") or 0) > 1920 else 20000
        xp = f"vbv-maxrate={r}:vbv-bufsize={r}"
        notes.append(f"x265 needs VBV for Dolby Vision: {xp} (kbit/s; --x265-params vbv-maxrate=... "
                     "to change)")
    return True, ["-dolbyvision", "1"], xp, notes


def orig_video_bytes(v, dur, seg_bps):
    """size of the original video track in bytes, and where the number comes from"""
    t = v.get("tags") or {}
    for k in ("NUMBER_OF_BYTES", "NUMBER_OF_BYTES-eng"):
        try:
            if int(t.get(k) or 0) > 0:
                return int(t[k]), "video size from track statistics"
        except ValueError:
            pass
    for x in (v.get("bit_rate"), t.get("BPS"), t.get("BPS-eng")):
        try:
            if x and int(x) > 0:
                return int(int(x) * dur / 8), "video size from track bit rate"
        except ValueError:
            pass
    return int(seg_bps * dur), "video size estimated from the segments' bit rate"


def join_params(*ps):
    return ":".join(x for x in ps if x)


def probe(path, extra=()):
    r = subprocess.run([FP, "-v", "error", "-show_streams", "-show_format", *extra,
                        "-of", "json", path], capture_output=True, text=True, errors="replace")
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        j = {}
    if "streams" not in j:
        sys.exit(f"error: ffprobe cannot read {path}: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    return j


def rate(s):
    n, d = (s.split("/") + ["1"])[:2]
    return float(n) / float(d) if float(d) else 0.0


def x265_params(v, crf, fps, extra):
    k = max(1, round(fps))
    p = ["log-level=error", f"crf={crf}", f"keyint={4 * k}", f"min-keyint={k}", "open-gop=0"]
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
                g = lambda key, m: round(r(sd[key]) * m)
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
    if extra:
        p.append(extra)
    return ":".join(p)


def x264_params(crf, fps, extra, il=None):
    # colour signalling: libx264 takes it from ffmpeg's -color_* options
    k = max(1, round(fps))
    p = [f"crf={crf}", f"keyint={4 * k}", f"min-keyint={k}", "open-gop=0"]
    if il:                                  # interlaced (MBAFF); tff/bff imply interlaced=1
        p.append(f"{il}=1")
    if extra:
        p.append(extra)
    return ":".join(p)


def color_opts(v):
    a = []
    for opt, key in (("-color_primaries", "color_primaries"), ("-color_trc", "color_transfer"),
                     ("-colorspace", "color_space"), ("-color_range", "color_range")):
        if v.get(key) and v[key] != "unknown":
            a += [opt, v[key]]
    return a


def hms(s):
    s = int(round(s))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


# ---------------------------------------------------------------- the measurement

class Job:
    def __init__(self, args, inp, v, dur):
        self.args, self.inp, self.v = args, inp, v
        self.fps = rate(v.get("avg_frame_rate") or "0") or rate(v.get("r_frame_rate") or "0")
        self.il, self.il_info = detect_interlace(inp, v, dur, args.interlaced)
        self.is50 = abs(self.fps - 50) < 0.6 and not self.il
        self.out_fps = self.fps / 2 if self.is50 else self.fps
        self.ten = "10" in (v.get("pix_fmt") or "") or "12" in (v.get("pix_fmt") or "")
        self.width = int(v.get("width") or 0)
        self.model = "vmaf_4k_v0.6.1" if self.width >= 2560 else "vmaf_v0.6.1"
        n = args.segments
        self.seglen = min(args.seglen, dur / (n + 1))
        self.starts = [dur * (i + 1) / (n + 1) - self.seglen / 2 for i in range(n)]
        self.tdir = args.tmpdir or tempfile.mkdtemp(
            prefix=".x265opt.", dir=os.path.dirname(os.path.abspath(inp)))
        os.makedirs(self.tdir, exist_ok=True)
        self.segs = []        # (path, seconds, bytes)

    def extract(self):
        log(f"segments: {len(self.starts)} x {self.seglen:.0f} s at " +
            ", ".join(hms(s) for s in self.starts) + " (copied, no re-encode)")
        for i, st in enumerate(self.starts):
            p = os.path.join(self.tdir, f"seg{i}.mkv")
            r = subprocess.run([FF, "-hide_banner", "-v", "error", "-y", "-ss", f"{st:.3f}",
                                "-i", self.inp, "-t", f"{self.seglen:.3f}", "-map",
                                f"0:{self.v['index']}", "-c", "copy", "-an", "-sn", "-dn",
                                "-map_chapters", "-1", "-map_metadata", "-1", p],
                               capture_output=True, text=True, errors="replace")
            if r.returncode or not os.path.exists(p):
                sys.exit(f"error: cannot extract segment {i}: {r.stderr.strip()[-300:]}")
            d = float(probe(p)["format"].get("duration") or self.seglen)
            self.segs.append((p, d, os.path.getsize(p)))
        self.orig_bytes = sum(b for _, _, b in self.segs)
        self.content = sum(d for _, d, _ in self.segs)
        log(f"original segments: {self.content:.0f} s, {self.orig_bytes / 1e6:.1f} MB "
            f"({self.orig_bytes * 8 / self.content / 1e6:.2f} Mbit/s)")

    def key(self, codec):
        a = self.args
        k = {"input": os.path.basename(self.inp), "size": os.path.getsize(self.inp),
             "starts": [round(s, 2) for s in self.starts], "seglen": round(self.seglen, 2),
             "x265_params": a.x265_params or "", "subsample": a.subsample, "version": 1}
        if self.dv(codec)[0]:               # Dolby Vision encodes (with VBV cap) differ
            k["dv"] = 1
        if self.il and codec == "x264":     # interlaced x264 encodes differ
            k["il"] = self.il
        if codec != "x265":                 # x265 key unchanged: version 1 caches stay valid
            k["codec"] = codec
            k["x265_params"] = getattr(a, PARAMS_OF[codec]) or ""
        return k

    def encode(self, codec, preset, crf, i):
        src = self.segs[i][0]
        dst = os.path.join(self.tdir, f"enc{i}.{codec}.{preset}.crf{crf:g}.mkv")
        vf = ["-vf", "framestep=2"] if self.is50 else []
        pix = "yuv420p10le" if self.enc_ten(codec) else "yuv420p"
        _, dvo, dvx, _ = self.dv(codec)
        if codec == "av1":
            params = ["-crf", f"{crf:g}", "-g", str(4 * max(1, round(self.out_fps)))]
            if self.args.av1_params:
                params += ["-svtav1-params", self.args.av1_params]
        elif codec == "x264":
            params = ["-x264-params", x264_params(crf, self.out_fps, self.args.x264_params, self.il)]
            if self.il:
                params += ["-field_order", "tt" if self.il == "tff" else "bb"]
        else:
            params = ["-x265-params", x265_params(self.v, crf, self.out_fps,
                                                  join_params(dvx, self.args.x265_params))]
        cmd = [FF, "-hide_banner", "-v", "error", "-nostdin", "-y", "-i", src, "-map", "0:v:0",
               *vf, "-c:v", CODECS[codec], "-preset", preset, "-pix_fmt", pix,
               *params, *dvo, *color_opts(self.v), "-an", "-sn", dst]
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        el = time.time() - t0
        if r.returncode:
            sys.exit(f"error: {codec} encode failed: {r.stderr.strip()[-500:]}\n  {' '.join(cmd)}")
        return dst, el

    def dv(self, codec):
        return dv_setup(self.v, codec, self.args.dv, self.args.x265_params)

    def enc_ten(self, codec):
        """encode in 10 bit? (AV1 and x265-10 always, others like the source)"""
        return self.ten or codec in TEN_BIT

    def vmaf(self, dst, i, codec):
        src = self.segs[i][0]
        tb = f"settb=1/{round(self.out_fps * 1000)},setpts=N*1000"   # frame-by-frame pairing
        if self.enc_ten(codec) and not self.ten:     # 10-bit encode of 8-bit source:
            tb = "format=yuv420p10le," + tb          # compare both in 10 bit (exact for ref)
        ref = ("framestep=2," if self.is50 else "") + tb
        lavfi = (f"[0:v:0]{tb}[d];[1:v:0]{ref}[r];[d][r]libvmaf=model=version={self.model}"
                 f":n_threads={os.cpu_count() or 4}:n_subsample={self.args.subsample}"
                 f":shortest=1:log_fmt=json:log_path=vmaf.json")
        r = subprocess.run([FF, "-hide_banner", "-v", "error", "-nostdin", "-i", dst, "-i", src,
                            "-lavfi", lavfi, "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace", cwd=self.tdir)
        jf = os.path.join(self.tdir, "vmaf.json")
        if r.returncode or not os.path.exists(jf):
            sys.exit(f"error: VMAF failed: {r.stderr.strip()[-500:]}")
        with open(jf) as f:
            fr = [x["metrics"]["vmaf"] for x in json.load(f)["frames"]]
        os.remove(jf)
        return fr

    def trial(self, codec, preset, crf):
        """encode + VMAF of all segments -> dict with mean, low1, bytes, enc seconds."""
        scores, nbytes, enc = [], 0, 0.0
        for i in range(len(self.segs)):
            log(f"\r  {preset:8s} crf {crf:<4g} segment {i + 1}/{len(self.segs)} encoding ...  ", end="")
            dst, el = self.encode(codec, preset, crf, i)
            enc += el
            nbytes += os.path.getsize(dst)
            log(f"\r  {preset:8s} crf {crf:<4g} segment {i + 1}/{len(self.segs)} VMAF ...      ", end="")
            scores += self.vmaf(dst, i, codec)
            os.remove(dst)
        print("\r" + " " * 60 + "\r", end="")
        s = sorted(scores)
        k = max(1, len(s) // 100)
        return {"mean": sum(s) / len(s), "low1": sum(s[:k]) / k, "min": s[0], "frames": len(s),
                "bytes": nbytes, "enc": enc}


def passes(r, a):
    return r["mean"] >= a.mean and r["low1"] > a.low


def line(preset, crf, r, orig, content):
    return (f"{preset:9s} crf {crf:<4g} VMAF {r['mean']:6.2f}  1%low {r['low1']:6.2f}  "
            f"size {100 * r['bytes'] / orig:5.1f}% (saved {100 - 100 * r['bytes'] / orig:5.1f}%)  "
            f"speed {content / r['enc']:5.2f}x")


def search(job, codec, cache, a):
    results = {}
    lo, hi = a.crf_range[codec]

    def get(preset, crf):
        k = f"{preset}/{crf:g}"
        if k in cache["trials"]:
            r = cache["trials"][k]
            tag = "(cached)"
        else:
            r = job.trial(codec, preset, crf)
            cache["trials"][k] = r
            save_cache(cache["path"], cache)
            tag = ""
        log(f"  {line(preset, crf, r, job.orig_bytes, job.content)}  "
            f"{'ok' if passes(r, a) else 'FAIL'} {tag}")
        return r

    prev = None
    for preset in a.codec_presets[codec]:
        log(f"\n{codec} {preset}:")
        tried = {}
        if prev is None:                    # binary search: highest passing CRF in [lo, hi]
            l, h, best = lo, hi, None
            while l <= h:
                m = (l + h) // 2
                tried[m] = get(preset, m)
                if passes(tried[m], a):
                    best, l = m, m + 1
                else:
                    h = m - 1
        else:                               # step from the previous preset's answer
            c = min(max(prev, lo), hi)
            tried[c] = get(preset, c)
            if passes(tried[c], a):
                while c < hi:
                    tried[c + 1] = get(preset, c + 1)
                    if not passes(tried[c + 1], a):
                        break
                    c += 1
                best = c
            else:
                best = None
                while c > lo:
                    c -= 1
                    tried[c] = get(preset, c)
                    if passes(tried[c], a):
                        best = c
                        break
        if best is None:
            results[preset] = (None, tried[lo] if lo in tried else None)
            log(f"  -> {codec} {preset}: even CRF {lo} does not reach the target")
        else:
            results[preset] = (best, tried[best])
            note = " (upper limit of the search, may go higher)" if best == hi else ""
            log(f"  -> {codec} {preset}: CRF {best}{note}")
            prev = best
    return results


def load_cache(path, key, fresh):
    c = {"key": key, "trials": {}}
    if not fresh and os.path.exists(path):
        try:
            with open(path) as f:
                old = json.load(f)
            if old.get("key") == key:
                c = old
            else:
                log(f"note: {path} is for other settings/segments, starting over")
        except (OSError, ValueError):
            pass
    c["path"] = path
    return c


def save_cache(path, cache):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({k: v for k, v in cache.items() if k != "path"}, f, indent=1)
    os.replace(tmp, path)


# ---------------------------------------------------------------- compare

def vbitrate(j, v):
    """video bit rate in bit/s from stream, mkvmerge BPS tag, or None"""
    for x in (v.get("bit_rate"), (v.get("tags") or {}).get("BPS"),
              (v.get("tags") or {}).get("BPS-eng")):
        try:
            if x and int(x) > 0:
                return int(x)
        except ValueError:
            pass
    return None


def first_video(path):
    j = probe(path)
    vs = [s for s in j["streams"] if s["codec_type"] == "video"
          and not s.get("disposition", {}).get("attached_pic")]
    if not vs:
        sys.exit(f"error: {path} has no video track")
    return j, vs[0]


def compare_parser(me):
    ap = argparse.ArgumentParser(
        prog=f"{me} compare", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="VMAF evaluation of an existing conversion (made by any tool) against "
                    "its original,\nwith the same segments, statistics and target as the "
                    "CRF search.",
        epilog=f"""examples:
  {me} compare orig.mkv conv.mkv
  {me} compare orig.mkv conv.mkv --offset 0.48   converted starts 0.48 s later
  {me} compare orig.mkv conv.mkv --segments 8    more coverage

version {VERSION}""")
    ap.add_argument("original", help="the source the conversion was made from (VMAF reference)")
    ap.add_argument("converted", help="the conversion to evaluate")
    g = ap.add_argument_group("target quality")
    g.add_argument("--mean", type=float, default=95.0, metavar="V",
                   help="minimum VMAF mean (default 95)")
    g.add_argument("--low", type=float, default=90.0, metavar="V",
                   help="the 1%% low must be above this (default 90)")
    g = ap.add_argument_group("segments and VMAF")
    g.add_argument("--segments", type=int, default=4, help="number of segments (default 4)")
    g.add_argument("--seglen", type=float, default=60, metavar="S",
                   help="length of each segment in seconds (default 60)")
    g.add_argument("--subsample", type=int, default=1, metavar="N",
                   help="VMAF on every N-th frame only (default 1: all)")
    g.add_argument("--offset", type=float, default=0.0, metavar="S",
                   help="the converted file's timestamps are S seconds later than the "
                        "original's (negative: earlier); default 0")
    ap.add_argument("--ffmpeg-dir", metavar="DIR",
                    help="ffmpeg/ffprobe from here (default /usr/local/ffmpeg/bin, then PATH)")
    return ap


def compare(argv):
    global LOG
    me = os.path.basename(sys.argv[0])
    ap = compare_parser(me)
    a = ap.parse_args(argv)
    for f in (a.original, a.converted):
        if not os.path.isfile(f):
            sys.exit(f"error: {f}: no such file")
    find_tools(a.ffmpeg_dir, [])

    jo, vo = first_video(a.original)
    jc, vc = first_video(a.converted)
    do = float(jo["format"].get("duration") or 0)
    dc = float(jc["format"].get("duration") or 0)
    if do < 60:
        sys.exit("error: original shorter than a minute")
    fo = rate(vo.get("avg_frame_rate") or "0") or rate(vo.get("r_frame_rate") or "0")
    fc = rate(vc.get("avg_frame_rate") or "0") or rate(vc.get("r_frame_rate") or "0")
    wo, ho = int(vo.get("width") or 0), int(vo.get("height") or 0)
    wc, hc = int(vc.get("width") or 0), int(vc.get("height") or 0)

    LOG = open(os.path.splitext(a.converted)[0] + ".x265opt.log", "a")
    LOG.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} x265opt.py version {VERSION}: "
              f"compare {' '.join(sys.argv[2:])}\n")

    def desc(path, v, fps, dur):
        return (f"{os.path.basename(path)}: {v.get('codec_name')} {v.get('width')}x"
                f"{v.get('height')} {v.get('pix_fmt')} {fps:.3f} fps, {dur / 60:.1f} min")
    log("original:  " + desc(a.original, vo, fo, do))
    log("converted: " + desc(a.converted, vc, fc, dc))
    if abs(dc - do) > max(2.0, 0.01 * do):
        log(f"WARNING: runtimes differ by {dc - do:+.1f} s - cut differently or speed changed "
            "(e.g. 25 -> 24 fps); segments may not line up")

    # frame rate matching: pair frame by frame at the lower rate
    dfil, rfil = [], []
    if fc and fo and abs(fc - fo) > 0.01:
        if abs(fo - 2 * fc) < 0.05:
            rfil.append("framestep=2")
        elif fc < fo:
            rfil.append(f"fps={vc.get('avg_frame_rate') or fc}")
        else:
            dfil.append(f"fps={vo.get('avg_frame_rate') or fo}")
    pair = min(fc or fo, fo or fc)
    if (wc, hc) != (wo, ho):
        dfil.append(f"scale={wo}:{ho}:flags=bicubic")
    ten = any(x in (v.get("pix_fmt") or "") for v in (vo, vc) for x in ("10", "12"))
    fmt = "format=" + ("yuv420p10le" if ten else "yuv420p")
    tb = f"settb=1/{round(pair * 1000)},setpts=N*1000"
    model = "vmaf_4k_v0.6.1" if wo >= 2560 else "vmaf_v0.6.1"
    log("matching: " + (", ".join(
        (["converted: " + ",".join(dfil)] if dfil else []) +
        (["original: " + ",".join(rfil)] if rfil else [])) or "none needed") +
        f"; pairs at {pair:g} fps; VMAF model {model}" +
        (f"; offset {a.offset:+g} s" if a.offset else ""))

    n = a.segments
    seglen = min(a.seglen, do / (n + 1))
    starts = [do * (i + 1) / (n + 1) - seglen / 2 for i in range(n)]
    log(f"segments: {n} x {seglen:.0f} s at " + ", ".join(hms(x) for x in starts))

    tdir = tempfile.mkdtemp(prefix=".x265opt.", dir=os.path.dirname(os.path.abspath(a.converted)))
    scores, segres = [], []
    t0 = time.time()
    try:
        for i, st in enumerate(starts):
            log(f"\r  segment {i + 1}/{n} VMAF ...", end="")
            sc = max(0.0, st + a.offset)
            lavfi = (f"[0:v:0]{','.join(dfil + [fmt, tb])}[d];"
                     f"[1:v:0]{','.join(rfil + [fmt, tb])}[r];"
                     f"[d][r]libvmaf=model=version={model}:n_threads={os.cpu_count() or 4}"
                     f":n_subsample={a.subsample}:shortest=1:log_fmt=json:log_path=vmaf.json")
            cmd = [FF, "-hide_banner", "-v", "error", "-nostdin",
                   "-ss", f"{sc:.3f}", "-t", f"{seglen:.3f}", "-i", os.path.abspath(a.converted),
                   "-ss", f"{st:.3f}", "-t", f"{seglen:.3f}", "-i", os.path.abspath(a.original),
                   "-lavfi", lavfi, "-f", "null", "-"]
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", cwd=tdir)
            jf = os.path.join(tdir, "vmaf.json")
            if r.returncode or not os.path.exists(jf):
                sys.exit(f"\nerror: VMAF failed: {r.stderr.strip()[-500:]}\n  {' '.join(cmd)}")
            with open(jf) as f:
                fr = [x["metrics"]["vmaf"] for x in json.load(f)["frames"]]
            os.remove(jf)
            if not fr:
                sys.exit(f"\nerror: no frames compared in segment {i + 1}")
            scores += fr
            segres.append((st, sum(fr) / len(fr), min(fr), len(fr)))
    except KeyboardInterrupt:
        sys.exit("\ninterrupted")
    finally:
        shutil.rmtree(tdir, ignore_errors=True)
    print("\r" + " " * 40 + "\r", end="")
    for st, m, mn, nf in segres:
        log(f"  segment at {hms(st):>7s}: VMAF {m:6.2f}  min {mn:6.2f}  ({nf} frames)")

    srt = sorted(scores)
    k = max(1, len(srt) // 100)
    mean, low1 = sum(srt) / len(srt), sum(srt[:k]) / k
    ok = mean >= a.mean and low1 > a.low
    so, sc_ = os.path.getsize(a.original), os.path.getsize(a.converted)
    bo, bc = vbitrate(jo, vo), vbitrate(jc, vc)
    log(f"\nRESULT {os.path.basename(a.converted)} vs. {os.path.basename(a.original)} "
        f"(target: VMAF mean >= {a.mean:g}, 1% low > {a.low:g}; {len(srt)} frames; "
        f"{hms(time.time() - t0)} total)")
    log(f"VMAF {mean:6.2f}  1%low {low1:6.2f}  min {srt[0]:6.2f}  -> "
        f"{'ok (indistinguishable by this target)' if ok else 'FAIL'}")
    log(f"file size {sc_ / 1e6:.0f} MB vs. {so / 1e6:.0f} MB = {100 * sc_ / so:.1f}% "
        f"(saved {100 - 100 * sc_ / so:.1f}%)" +
        (f"; video {bc / 1e6:.2f} vs. {bo / 1e6:.2f} Mbit/s = {100 * bc / bo:.1f}%"
         if bo and bc else ""))
    if mean < 60:
        log("WARNING: very low score - the files are probably not aligned in time; "
            "check --offset (or a different cut/speed)")
    return 0 if ok else 2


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
    for v in range(remote, VERSION, -1):
        cm = re.search(r"^# Version %d\n(.*?)(?=^# Version \d+\n|^# =+)" % v, new, re.M | re.S)
        if cm:
            print(f"  Version {v}:")
            for ln in cm.group(1).splitlines():
                if ln.strip("# "):
                    print("  " + ln[1:].rstrip())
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
    os.replace(tmp, me)
    print(f"updated {me} to version {remote} (previous version kept as {os.path.basename(backup)})")
    return 0


# ---------------------------------------------------------------- command line

def search_parser(me):
    RF = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(
        prog=f"{me} [search]", formatter_class=RF,
        description="Find, per codec and preset, the highest CRF whose re-encode is still "
                    "indistinguishable\nfrom the original by VMAF (the default command: "
                    "'search' may be omitted).\n\n" + DETAILS,
        epilog=f"""examples:
  {me} film.mkv                        all five presets, default target
  {me} film.mkv --presets medium,slow  only these
  {me} film.mkv --codec x264,x265      compare x264 with x265
  {me} film.mkv --codec x265,av1 --presets fast,medium --av1-presets 8,6
                                       x265 against AV1 (SVT-AV1)
  {me} film.mkv --codec x265,x265-10   8-bit against 10-bit HEVC
  {me} film.mkv --mean 93 --low 88     "good enough" instead of indistinguishable

version {VERSION}""")
    ap.add_argument("input", help="video file (mkv, mp4, ts, ...)")
    g = ap.add_argument_group("target quality")
    g.add_argument("--mean", type=float, default=95.0, metavar="V",
                   help="minimum VMAF mean (default 95: indistinguishable on average)")
    g.add_argument("--low", type=float, default=90.0, metavar="V",
                   help="the 1%% low must be above this (default 90: no visible dips in hard scenes)")
    g = ap.add_argument_group("search")
    g.add_argument("--codec", default="x265", metavar="C",
                   help="x265, x264, av1 (SVT-AV1, software, 10 bit) or a comma-separated "
                        "list such as x264,x265,x265-10,av1 to compare; x265-10 = x265 "
                        "in 10 bit also for 8-bit sources (default x265)")
    g.add_argument("--presets", default=",".join(PRESETS),
                   help="comma-separated x264/x265 presets (default %(default)s)")
    g.add_argument("--crf-min", type=int, default=16, help="lowest x264/x265 CRF tried (default 16)")
    g.add_argument("--crf-max", type=int, default=34, help="highest x264/x265 CRF tried (default 34)")
    g.add_argument("--av1-presets", default=",".join(AV1_PRESETS), metavar="P",
                   help="comma-separated SVT-AV1 presets 0..13, faster first "
                        "(default %(default)s)")
    g.add_argument("--av1-crf-min", type=int, default=20, help="lowest AV1 CRF tried (default 20)")
    g.add_argument("--av1-crf-max", type=int, default=50, help="highest AV1 CRF tried (default 50)")
    g.add_argument("--x265-params", default="", metavar="P",
                   help="extra x265 parameters for all encodes, e.g. 'aq-mode=3' or 'tune=grain'")
    g.add_argument("--x264-params", default="", metavar="P",
                   help="extra x264 parameters for all encodes, e.g. 'aq-mode=3' or 'psy-rd=1.0,0.15'")
    g.add_argument("--av1-params", default="", metavar="P",
                   help="extra SVT-AV1 parameters (-svtav1-params), e.g. 'tune=0' or "
                        "'enable-overlays=1:scd=1'")
    g.add_argument("--dv", choices=["auto", "off"], default="auto",
                   help="Dolby Vision sources: auto (default) keeps Dolby Vision (x265: profile "
                        "8.1, AV1: profile 10), off drops it")
    g.add_argument("--interlaced", choices=["auto", "tff", "bff", "no"], default="auto",
                   help="interlaced source: auto (default: detect with idet), tff/bff force "
                        "interlaced with that field order, no = treat as progressive; x264 "
                        "encodes interlaced sources interlaced")
    g = ap.add_argument_group("segments and VMAF")
    g.add_argument("--segments", type=int, default=4, help="number of segments (default 4)")
    g.add_argument("--seglen", type=float, default=60, metavar="S",
                   help="length of each segment in seconds (default 60)")
    g.add_argument("--subsample", type=int, default=1, metavar="N",
                   help="VMAF on every N-th frame only (default 1: all)")
    g = ap.add_argument_group("files and tools")
    g.add_argument("--fresh", action="store_true", help="ignore cached results from an earlier run")
    g.add_argument("--keep", action="store_true", help="keep the temporary segment files")
    g.add_argument("--tmpdir", metavar="DIR",
                   help="directory for the segments (default: hidden directory next to the input)")
    g.add_argument("--ffmpeg-dir", metavar="DIR",
                   help="ffmpeg/ffprobe from here (default /usr/local/ffmpeg/bin, then PATH)")
    ap.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return ap


def encode_parser(me):
    ap = argparse.ArgumentParser(
        prog=f"{me} encode", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Re-encode a video file into MKV: the video track with the chosen codec, "
                    "preset and CRF\n(the same encoder settings as the search), all other "
                    "tracks copied unchanged.\n\ndefaults (preset, CRF up to 1080p / above):\n" +
                    "\n".join(f"  {c:8s} {p:5s} {lo} / {hi}" for c, (p, lo, hi) in ENC_DEFAULTS.items()),
        epilog=f"""examples:
  {me} encode film.mkv                       x265 fast, CRF 21 (27 above 1080p)
  {me} encode film.mkv --crf 23 --preset medium -o small.mkv
  {me} encode film.mkv --codec av1 --preset 4 --crf 32 --check
  {me} encode film.mkv --codec av1 --start 600 --duration 30 -o test.mkv
                                             30 s test piece from 10:00

version {VERSION}""")
    ap.add_argument("input", help="video file (mkv, mp4, ts, ...)")
    g = ap.add_argument_group("video encoding")
    g.add_argument("--codec", default="x265", choices=list(CODECS),
                   help="x265 (default), x265-10, x264 or av1")
    g.add_argument("--preset", metavar="P",
                   help="encoder preset (x264/x265 names, AV1 0..13; default: see above)")
    g.add_argument("--crf", type=float, metavar="N", help="CRF (default: see above)")
    g.add_argument("--keep-fps", action="store_true",
                   help="keep 50 fps (default: 50 fps is treated as doubled 25p, framestep=2)")
    g.add_argument("--x265-params", default="", metavar="P", help="extra x265 parameters")
    g.add_argument("--x264-params", default="", metavar="P", help="extra x264 parameters")
    g.add_argument("--av1-params", default="", metavar="P",
                   help="extra SVT-AV1 parameters (-svtav1-params)")
    g.add_argument("--dv", choices=["auto", "off"], default="auto",
                   help="Dolby Vision sources: auto (default) keeps Dolby Vision (x265: profile "
                        "8.1, AV1: profile 10), off drops it")
    g.add_argument("--interlaced", choices=["auto", "tff", "bff", "no"], default="auto",
                   help="interlaced source: auto (default: detect with idet), tff/bff force "
                        "interlaced with that field order, no = treat as progressive; x264 "
                        "encodes interlaced sources interlaced")
    g.add_argument("--start", type=float, metavar="S",
                   help="start at S seconds (for a test piece; default: from the beginning)")
    g.add_argument("--duration", type=float, metavar="S",
                   help="encode only S seconds (for a test piece; default: all)")
    g = ap.add_argument_group("output")
    g.add_argument("-o", "--output", metavar="FILE", help="output file (default <input>.CODEC.mkv)")
    g.add_argument("--force", action="store_true", help="overwrite an existing output file")
    g.add_argument("--check", action="store_true",
                   help="afterwards run compare (VMAF) of the result against the input")
    ap.add_argument("--ffmpeg-dir", metavar="DIR",
                    help="ffmpeg/ffprobe from here (default /usr/local/ffmpeg/bin, then PATH)")
    return ap


def encode(argv):
    global LOG
    me = os.path.basename(sys.argv[0])
    ap = encode_parser(me)
    a = ap.parse_args(argv)
    if not os.path.isfile(a.input):
        sys.exit(f"error: {a.input}: no such file")
    codec = a.codec
    find_tools(a.ffmpeg_dir, [codec], need_vmaf=a.check)

    j = probe(a.input)
    vids = [x for x in j["streams"] if x["codec_type"] == "video"]
    main_v = [x for x in vids if not x.get("disposition", {}).get("attached_pic")]
    if not main_v:
        sys.exit(f"error: {a.input} has no video track")
    v = main_v[0]
    k = vids.index(v)                       # position among video streams -> :v:K
    dur = float(j["format"].get("duration") or 0)
    fps = rate(v.get("avg_frame_rate") or "0") or rate(v.get("r_frame_rate") or "0")
    il, il_info = detect_interlace(a.input, v, dur, a.interlaced)
    is50 = abs(fps - 50) < 0.6 and not a.keep_fps and not il
    out_fps = fps / 2 if is50 else fps
    ten = any(x in (v.get("pix_fmt") or "") for x in ("10", "12")) or codec in TEN_BIT
    big = int(v.get("width") or 0) > 1920 or int(v.get("height") or 0) > 1088
    dpreset, crf_lo, crf_hi = ENC_DEFAULTS[codec]
    preset = a.preset or dpreset
    crf = a.crf if a.crf is not None else (crf_hi if big else crf_lo)
    if codec == "av1":
        if not (preset.isdigit() and 0 <= int(preset) <= 13):
            ap.error("--preset: SVT-AV1 presets are numbers 0..13")
    elif preset not in ALL_PRESETS:
        ap.error(f"--preset: unknown {codec} preset {preset!r}")

    outp = a.output or os.path.splitext(a.input)[0] + f".{codec}.mkv"
    if os.path.abspath(outp) == os.path.abspath(a.input):
        sys.exit("error: output would overwrite the input")
    if os.path.exists(outp) and not a.force:
        sys.exit(f"error: {outp} exists (--force to overwrite)")
    part = outp + ".part"

    sv = f":v:{k}"
    dvon, dvo, dvx, dvnotes = dv_setup(v, codec, a.dv, a.x265_params)
    dvo = [x + sv if x.startswith("-") else x for x in dvo]
    if codec == "av1":
        vp = [f"-crf{sv}", f"{crf:g}", f"-g{sv}", str(4 * max(1, round(out_fps)))]
        if a.av1_params:
            vp += [f"-svtav1-params{sv}", a.av1_params]
    elif codec == "x264":
        vp = [f"-x264-params{sv}", x264_params(f"{crf:g}", out_fps, a.x264_params, il)]
        if il:
            vp += [f"-field_order{sv}", "tt" if il == "tff" else "bb"]
    else:
        vp = [f"-x265-params{sv}", x265_params(v, f"{crf:g}", out_fps,
                                               join_params(dvx, a.x265_params))]
    col = color_opts(v)
    col = [x + sv if x.startswith("-") else x for x in col]
    subs = [x for x in j["streams"] if x["codec_type"] == "subtitle"]
    sconv = []
    for n, x in enumerate(subs):
        if x.get("codec_name") == "mov_text":
            sconv += [f"-c:s:{n}", "srt"]
    ndata = sum(1 for x in j["streams"] if x["codec_type"] == "data")

    cmd = [FF, "-hide_banner", "-nostdin", "-v", "error", "-stats", "-y",
           *(["-ss", f"{a.start:g}"] if a.start else []),
           *(["-t", f"{a.duration:g}"] if a.duration else []), "-i", a.input,
           "-map", "0", "-map", "-0:d", "-c", "copy", *sconv,
           f"-c{sv}", CODECS[codec], f"-preset{sv}", preset,
           f"-pix_fmt{sv}", "yuv420p10le" if ten else "yuv420p",
           *([f"-filter{sv}", "framestep=2"] if is50 else []),
           *vp, *dvo, *col, "-f", "matroska", part]

    LOG = open(os.path.splitext(outp)[0] + ".x265opt.log", "a")
    LOG.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} x265opt.py version {VERSION}: "
              f"encode {' '.join(argv)}\n")
    log(f"{os.path.basename(a.input)}: {v.get('codec_name')} {v.get('width')}x{v.get('height')} "
        f"{v.get('pix_fmt')} {fps:.3f} fps, {dur / 60:.1f} min, {len(j['streams'])} tracks")
    log(f"encode: {codec} ({CODECS[codec]}) preset {preset} CRF {crf:g}, "
        f"{'10' if ten else '8'} bit, {out_fps:g} fps" + (" (framestep=2)" if is50 else "") +
        "; other tracks copied" + (f"; {ndata} data track(s) dropped" if ndata else "") +
        (f"; {len(sconv) // 2} mov_text subtitle(s) -> SRT" if sconv else ""))
    log(f"scan: {il_info}")
    if il_note(il, codec):
        log(il_note(il, codec))
    for n in dvnotes:
        log(n)
    log(f"output: {outp}")
    LOG.write("command: " + " ".join(cmd) + "\n")
    t0 = time.time()
    try:
        r = subprocess.run(cmd, stderr=None,        # -stats progress goes to the terminal
                           env=dict(os.environ, SVT_LOG=os.environ.get("SVT_LOG", "2")))
    except KeyboardInterrupt:
        r = None
    el = time.time() - t0
    if r is None or r.returncode:
        if os.path.exists(part):
            os.remove(part)
        sys.exit("\ninterrupted" if r is None else
                 f"error: ffmpeg failed (exit {r.returncode}); command in "
                 f"{os.path.splitext(outp)[0]}.x265opt.log")
    os.replace(part, outp)
    if a.start or a.duration:               # piece: scale sizes and speed to its length
        piece = min(a.duration or dur, max(0.0, dur - (a.start or 0)))
        so = os.path.getsize(outp)
        log(f"done in {hms(el)} (speed {piece / el:.2f}x): {so / 1e6:.1f} MB for {piece:g} s "
            f"({so * 8 / piece / 1e6:.2f} Mbit/s, all tracks)")
        if a.check:
            log("note: --check compares with the whole input, skipped for a piece")
        return 0
    si, so = os.path.getsize(a.input), os.path.getsize(outp)
    log(f"done in {hms(el)} (speed {dur / el:.2f}x): {so / 1e6:.0f} MB vs. {si / 1e6:.0f} MB = "
        f"{100 * so / si:.1f}% (saved {100 - 100 * so / si:.1f}%), whole files")
    if a.check:
        LOG.close()
        LOG = None
        log("")
        return compare([a.input, outp] + (["--ffmpeg-dir", a.ffmpeg_dir] if a.ffmpeg_dir else []))
    return 0


def selfupdate_parser(me):
    sp = argparse.ArgumentParser(prog=f"{me} selfupdate",
                                 description="update this script from GitHub (raw file of "
                                             "the main branch), after showing the changes")
    sp.add_argument("--yes", "-y", action="store_true", help="replace without asking")
    return sp


def overview(me, full=False):
    parsers = [("search", search_parser(me)), ("encode", encode_parser(me)),
               ("compare", compare_parser(me)), ("selfupdate", selfupdate_parser(me))]
    print(__doc__.strip("\n"))
    print("\nusage of the commands:")
    for name, p in parsers:
        u = p.format_usage().replace("usage: ", "", 1).rstrip()
        print("\n  " + u.replace("\n", "\n  "))
    print(f"\n{me} COMMAND -h shows the options of one command, {me} help all of them.")
    print(f"version {VERSION}")
    if full:
        for name, p in parsers:
            print("\n" + "=" * 78 + f"\n{name}\n" + "=" * 78)
            print(p.format_help().rstrip())


# ---------------------------------------------------------------- main

def main():
    global LOG
    me = os.path.basename(sys.argv[0])
    argv = sys.argv[1:]
    cmd = argv[0] if argv else ""
    if not argv or cmd in ("-h", "--help"):
        overview(me)
        return 0 if argv else 1
    if cmd == "help" and not os.path.exists("help"):
        overview(me, full=True)
        return 0
    if cmd == "selfupdate" and not os.path.exists("selfupdate"):
        return selfupdate(selfupdate_parser(me).parse_args(argv[1:]).yes)
    if cmd == "compare" and not os.path.exists("compare"):
        return compare(argv[1:])
    if cmd == "encode" and not os.path.exists("encode"):
        return encode(argv[1:])
    if cmd == "search" and not os.path.exists("search"):
        argv = argv[1:]

    ap = search_parser(me)
    a = ap.parse_args(argv)

    a.codecs = [c.strip().lower() for c in a.codec.split(",") if c.strip()]
    if not a.codecs or [c for c in a.codecs if c not in CODECS]:
        ap.error(f"--codec: use x265, x265-10, x264, av1 or a comma-separated list "
                 f"(got {a.codec!r})")
    a.codecs = list(dict.fromkeys(a.codecs))
    a.presets = [p.strip() for p in a.presets.split(",") if p.strip()]
    bad = [p for p in a.presets if p not in ALL_PRESETS]
    if bad:
        ap.error(f"unknown preset(s): {', '.join(bad)}")
    if a.crf_min > a.crf_max:
        ap.error("--crf-min is larger than --crf-max")
    a.av1_presets = [p.strip() for p in a.av1_presets.split(",") if p.strip()]
    if [p for p in a.av1_presets if not (p.isdigit() and 0 <= int(p) <= 13)]:
        ap.error("--av1-presets: SVT-AV1 presets are numbers 0..13")
    if not 0 <= a.av1_crf_min <= a.av1_crf_max <= 63:
        ap.error("--av1-crf-min/--av1-crf-max: need 0 <= min <= max <= 63")
    a.codec_presets = {"x265": a.presets, "x265-10": a.presets, "x264": a.presets,
                       "av1": a.av1_presets}
    a.crf_range = {c: (a.crf_min, a.crf_max) for c in ("x265", "x265-10", "x264")}
    a.crf_range["av1"] = (a.av1_crf_min, a.av1_crf_max)
    if not os.path.isfile(a.input):
        sys.exit(f"error: {a.input}: no such file")
    find_tools(a.ffmpeg_dir, a.codecs)

    j = probe(a.input)
    vs = [s for s in j["streams"] if s["codec_type"] == "video"
          and not s.get("disposition", {}).get("attached_pic")]
    if not vs:
        sys.exit(f"error: {a.input} has no video track")
    v = vs[0]
    dur = float(j["format"].get("duration") or 0)
    if dur < 60:
        sys.exit("error: input shorter than a minute")
    base = os.path.splitext(a.input)[0]
    LOG = open(base + ".x265opt.log", "a")
    LOG.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} x265opt.py version {VERSION}: "
              f"{' '.join(argv)}\n")

    job = Job(a, a.input, v, dur)
    log(f"{os.path.basename(a.input)}: {v.get('codec_name')} {v.get('width')}x{v.get('height')} "
        f"{v.get('pix_fmt')} {job.fps:.3f} fps, {dur / 60:.1f} min")
    log(f"re-encode: {'/'.join(a.codecs)} at {job.out_fps:g} fps" + (" (50 fps -> framestep=2)" if job.is50 else "") +
        f", {'10' if job.ten else '8'} bit" + ((f" ({'/'.join(c for c in a.codecs if c in TEN_BIT)}: 10 bit)"
        if not job.ten and any(c in TEN_BIT for c in a.codecs) else "")) +
        f"; VMAF model {job.model}; target mean >= {a.mean:g}, "
        f"1% low > {a.low:g}")
    log(f"scan: {job.il_info}")
    for c in a.codecs:
        if il_note(job.il, c):
            log(il_note(job.il, c))
    if job.il:
        log("VMAF: compares the woven (interlaced) frames of original and encode")
    seen = set()
    for c in a.codecs:
        for n in job.dv(c)[3]:
            if n not in seen:
                seen.add(n)
                log(f"{c}: {n}")

    def cleanup(*_):
        if not a.keep and not a.tmpdir:
            shutil.rmtree(job.tdir, ignore_errors=True)
    signal.signal(signal.SIGTERM, lambda *x: (cleanup(), sys.exit(1)))
    t0 = time.time()
    try:
        job.extract()
        res = {}
        for codec in a.codecs:
            cpath = base + (".x265opt.json" if codec == "x265" else f".x265opt.{codec}.json")
            cache = load_cache(cpath, job.key(codec), a.fresh)
            if cache["trials"]:
                log(f"continuing with {len(cache['trials'])} cached {codec} trials from {cpath}")
            res[codec] = search(job, codec, cache, a)
    except KeyboardInterrupt:
        cleanup()
        sys.exit("\ninterrupted (finished trials are cached, run again to continue)")
    finally:
        if a.keep:
            log(f"segments kept in {job.tdir}")
    cleanup()

    log(f"\nRESULT for {os.path.basename(a.input)} (target: VMAF mean >= {a.mean:g}, "
        f"1% low > {a.low:g}; {job.content:.0f} s of content; {hms(time.time() - t0)} total)")
    insize = os.path.getsize(a.input)
    vbytes, src_v = orig_video_bytes(v, dur, job.orig_bytes / job.content)
    vbytes = min(vbytes, insize)
    other = insize - vbytes
    gb = lambda b: f"{b / 1e9:.2f} GB" if b >= 1e9 else f"{b / 1e6:.0f} MB"
    log(f"original: video {gb(vbytes)} + other tracks {gb(other)} = {gb(insize)}")
    log(f"{'codec':7s} {'preset':9s} {'CRF':>4s} {'VMAF':>6s} {'1%low':>6s} {'size':>6s} "
        f"{'saved':>6s} {'speed':>6s} {'video':>8s}  est. full size")
    for codec in a.codecs:
        for p in a.codec_presets[codec]:
            crf, r = res[codec][p]
            if r is None:
                log(f"{codec:7s} {p:9s}  (no result)")
                continue
            vid = vbytes * r["bytes"] / job.orig_bytes
            fs = f"{gb(vid):>8s}  {gb(other + vid)}"
            log(f"{codec:7s} {p:9s} {('<' + str(a.crf_range[codec][0])) if crf is None else crf:>4} {r['mean']:6.2f} "
                f"{r['low1']:6.2f} {100 * r['bytes'] / job.orig_bytes:5.1f}% "
                f"{100 - 100 * r['bytes'] / job.orig_bytes:5.1f}% {job.content / r['enc']:5.2f}x  {fs}" +
                ("  (target not reached)" if crf is None else ""))
    log(f"size/saved: video bytes vs. the original's same segments; video: estimated video "
        f"track; est. full size: video + other tracks unchanged ({src_v}); "
        "speed: content time / encode time")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# ============================================================================
# PROMPTS TO REPRODUCE THIS SCRIPT (version 10)
# ----------------------------------------------------------------------------
# MAINTENANCE RULE: whenever a new version of this script is generated,
#   1. increase VERSION and add an entry to the CHANGELOG at the top,
#   2. update this prompt list so that it, given alone to an assistant,
#      reproduces the new version (merge new requirements into the prompts,
#      do not just append a history of fixes).
#
# Prompt 1:
#   Write a small Python 3 script "x265opt.py" (standard library only,
#   external tools ffmpeg/ffprobe with libx265 and libvmaf, looked for in
#   /usr/local/ffmpeg/bin, then PATH; --ffmpeg-dir) to find the best x265
#   parameters for re-encoding a video file (mkv with a video track).
#   - Copy (no re-encode) 4 segments of 1 minute at 20/40/60/80% of the
#     runtime (--segments, --seglen) into a hidden temp dir next to the
#     input; they are encode source and VMAF reference. Original size =
#     bytes of these copied segments.
#   - Input of ~50 fps: re-encode at 25 fps with -vf framestep=2 and
#     compare against framestep=2 of the reference; other rates are kept.
#     x265 with log-level=error, keyint 4 s, min-keyint 1 s, open-gop=0,
#     10-bit output for 10/12-bit sources, colour signalling and HDR10
#     metadata (master-display, max-cll) taken over from the source;
#     --x265-params adds more.
#   - VMAF: libvmaf vmaf_v0.6.1 (vmaf_4k_v0.6.1 from 2560 px wide), all
#     frames (--subsample), frames paired by settb/setpts=N, json log in
#     the temp dir. Pool the frames of all segments: mean and 1% low (mean
#     of the worst 1%). Target: mean >= 95 (--mean) and 1% low > 90 (--low).
#   - For each preset veryfast, faster, fast, medium, slow (--presets) find
#     the highest integer CRF in 16..34 (--crf-min/--crf-max) that reaches
#     the target: binary search for the first preset, then step up/down
#     from the previous preset's result. Print every trial (CRF, VMAF mean,
#     1% low, size % of original, saved %, speed).
#   - Speed = content seconds / encode wall seconds (1 min encoded in
#     1 min = 1.0); VMAF time not counted.
#   - Final list, one line per preset: CRF, VMAF mean, 1% low, size % and
#     saved % vs. the original segments, speed, estimated full file size;
#     mark presets that miss the target even at the lowest CRF and results
#     at the upper CRF limit.
#   - Cache every trial in <input>.x265opt.json (keyed by input name/size,
#     segment positions, extra params, subsample) so an interrupted run
#     continues; --fresh ignores it. Append all output to <input>.x265opt.log.
#     Remove temp files (also on Ctrl-C) unless --keep.
#   - --codec x265 (default), x264, or a comma-separated list (x264,x265)
#     to compare: the whole search runs per codec with libx264 resp.
#     libx265, same presets, keyint/min-keyint/open-gop=0, framestep and
#     bit depth; x264 gets colour signalling only through ffmpeg's
#     -color_primaries/-color_trc/-colorspace/-color_range (no HDR10
#     metadata); --x264-params adds extra x264 parameters. Each codec has
#     its own cache (x265: <input>.x265opt.json with the same key as
#     before, so old caches stay valid; x264: <input>.x265opt.x264.json).
#     The final table has a codec column, codecs in the given order.
#   - --codec av1: SVT-AV1 (libsvtav1, software only), always 10-bit
#     yuv420p10le, -crf, -g of 4 s, -preset from --av1-presets (numbers
#     0..13, default 8,6,4, faster first; the same step search), CRF range
#     --av1-crf-min/--av1-crf-max (default 20..50, max 63), --av1-params
#     -> -svtav1-params, cache <input>.x265opt.av1.json. --presets and
#     --crf-min/--crf-max apply to x264/x265 only. When the encode is
#     10-bit but the source 8-bit, VMAF gets format=yuv420p10le on both
#     sides before the frame pairing.
#   - --codec x265-10: libx265 forced to 10 bit (yuv420p10le, Main10) also
#     for 8-bit sources; same presets/CRF range/--x265-params as x265, VMAF
#     in 10 bit like AV1, cache <input>.x265opt.x265-10.json; error if
#     "ffmpeg -h encoder=libx265" does not list yuv420p10le. Codec column
#     of the final table 7 characters wide.
#   - Command "compare ORIGINAL CONVERTED" (first parameter): no encoding,
#     only VMAF of a conversion made by any tool against its original,
#     same segment positions (from the original's runtime; --segments,
#     --seglen), model, pooled mean / 1% low / min, target (--mean, --low)
#     and --subsample. Decode both with accurate input seeking (-ss/-t
#     before each -i; --offset S shifts the converted file). Scale the
#     converted to the original's size with bicubic if different; match
#     frame rates on the higher-rate side (framestep=2 for exactly half,
#     else fps=); both to yuv420p or yuv420p10le if either is >8 bit; pair
#     with settb/setpts=N. Print per-segment mean/min, the result with
#     ok/FAIL (exit code 0/2), file size and video bit rate ratios (stream
#     bit_rate or mkvmerge BPS tag); warn if runtimes differ (> 2 s and
#     1%) or the mean is < 60 (probably misaligned). Log to
#     <converted>.x265opt.log.
#   - Command "encode INPUT" (first parameter): re-encode the whole file
#     into MKV with ffmpeg -map 0 -map -0:d -c copy, only the first real
#     (non-cover-art) video track encoded via :v:K stream specifiers with
#     --codec (x265 default, x265-10, x264, av1), --preset, --crf (defaults
#     x265/x265-10 fast CRF 21 up to 1080p, 27 above; x264 fast 19/24; AV1
#     6, 30/35) and the same encoder parameters, 10-bit rules and colour
#     signalling as the search; 50 fps -> framestep=2 unless --keep-fps;
#     mov_text subtitles -> srt; extra params as in the search. Output
#     <input>.CODEC.mkv or -o, written to <output>.part and renamed,
#     --force to overwrite, ffmpeg -stats progress on the terminal; print
#     sizes and speed; --check runs compare on the result. Stream
#     specifiers: -c:v:K is written as -c + ":v:K" (never "-c:v" + ":v:K").
#     --start/--duration (input -ss/-t) encode a test piece; then print
#     size and Mbit/s of the piece and skip --check. Log to
#     <output>.x265opt.log (including the ffmpeg command).
#   - Help: x265opt.py without arguments or -h prints the module docstring
#     (command list) and the argparse usage line of every command
#     (search, encode, compare, selfupdate); COMMAND -h the full help of
#     one; "help" all of them. The search is the default command, the
#     word "search" may be given. Each command's parser is built by its
#     own function. Search help explains the method (DETAILS text).
#   - Dolby Vision (search and encode, option --dv auto|off): if the
#     probed source has a "DOVI configuration record" (dv_profile,
#     dv_bl_signal_compatibility_id, el_present_flag), x265/x265-10/av1
#     encodes get -dolbyvision 1 (with stream specifier in encode) when
#     "ffmpeg -h encoder=..." lists the option (ffmpeg >= 7.0), else a
#     note that DV is dropped. x265 additionally gets vbv-maxrate =
#     vbv-bufsize = 40000 above 1080p / 20000 up to 1080p (x265 refuses
#     DV without VBV/HRD) unless --x265-params contains vbv-maxrate.
#     Notes: target profile (8.1 for HDR10-compatible sources incl.
#     profile 7, 5 stays 5, AV1 profile 10), EL dropped (no loss for MEL,
#     check with makemkvcon), profile 5 without HDR10 fallback, x264 cannot
#     carry DV. --dv off: -dolbyvision 0. Search cache key gets dv=1 when
#     DV is encoded.
#   - Result table: original video track size from its NUMBER_OF_BYTES
#     tag, else bit_rate/BPS x duration, else segment bytes/s x duration;
#     print "original: video X + other tracks Y"; column "video" = that
#     size x segment ratio; "est. full size" = other tracks + video.
#   - Interlace (search and encode, --interlaced auto|tff|bff|no): auto runs
#     ffmpeg -vf idet on 10 s at 30/50/70% of the input (-ss before -i,
#     -v info, parse the last "Multi frame detection" line of each run) and
#     sums TFF/BFF/progressive; interlaced if the larger of TFF/BFF is
#     > progressive and >= 4x the smaller (similar TFF and BFF counts =
#     motion in progressive content), order by the larger count; no idet result -> ffprobe field_order
#     (tt/tb = TFF, bb/bt = BFF). Log "scan: ..." with counts, field_order
#     and a note if they disagree; "progressive content in an interlaced
#     stream" when flags say interlaced but idet says progressive.
#     Interlaced: x264 gets x264-params tff=1 / bff=1 plus -field_order
#     tt/bb; other codecs a warning (encoded as woven progressive frames);
#     never framestep=2. x264 cache key gets il=tff/bff.
#   - Help with grouped options and examples; --version.
#   Add a changelog comment at the top (numeric versions, VERSION constant)
#   and this prompt list at the end, and keep both updated with every new
#   version. Command "selfupdate [--yes]" (first parameter): fetch
#   https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/
#   x265opt.py (plain raw URL, no GitHub API), compare VERSION, show the
#   changelog entries of newer versions, check that the file compiles, ask
#   (or --yes; no terminal -> refuse), keep the old file as <name>.v<N> and
#   replace atomically.
# ============================================================================
