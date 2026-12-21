#!/usr/bin/env python3
"""fixsubs.py - repair MKVs whose subtitle tracks start hours after the
video (ARD subtitles with broadcast time code 10:00:00 instead of 0; such
files look 11 hours long and players cannot seek in them).

Reads MKV file names from stdin, one per line:

  find /disk -name '*.mkv' | fixsubs.py --dry-run     prints OK or NEEDFIX <file>
  find /disk -name '*.mkv' | fixsubs.py               prints OK or FIXED <file>

Only the subtitle timestamps are moved back by whole hours (ffmpeg -c copy,
all tracks, names and default/forced flags unchanged). The fixed copy
replaces the original by an atomic rename (owner and permissions kept);
other hard links to the original keep the old, unfixed file.
Errors go to stderr as "ERROR <file>: reason". Needs ffmpeg and ffprobe.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def probe(args, path):
    r = subprocess.run(["ffprobe", "-v", "error"] + args + [str(path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout


def video_duration(path):
    """seconds, from the first video stream (MKV: its DURATION tag)"""
    j = json.loads(probe(["-select_streams", "v:0", "-show_entries",
                          "stream=duration:stream_tags=DURATION", "-of", "json"], path) or "{}")
    st = (j.get("streams") or [{}])[0]
    d = st.get("duration") or (st.get("tags") or {}).get("DURATION")
    if not d:
        return None
    if ":" in str(d):
        h, m, s = str(d).split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    return float(d)


def file_duration(path):
    try:
        return float(probe(["-show_entries", "format=duration", "-of", "csv=p=0"], path).strip())
    except ValueError:
        return None


def check(path):
    """(streams, {subtitle stream index: seconds to subtract})"""
    vdur = video_duration(path)
    streams = json.loads(probe(["-show_entries", "stream=index,codec_type:stream_disposition",
                                "-of", "json"], path) or "{}").get("streams", [])
    if not vdur or not streams:
        raise RuntimeError("cannot read it")
    shifts = {}
    for st in streams:
        if st.get("codec_type") != "subtitle":
            continue
        # MKV stores no start time per track: take the first packet's time
        first = probe(["-select_streams", str(st["index"]), "-show_entries", "packet=pts_time",
                       "-read_intervals", "%+#1", "-of", "csv=p=0"], path).split()
        try:
            start = float(first[0].strip(","))
        except (IndexError, ValueError):
            continue
        if start >= max(vdur, 1800):
            shifts[st["index"]] = int(start // 3600) * 3600
    return vdur, streams, shifts


def fix(path, vdur, streams, shifts):
    tmp = path.with_name(".fixsubs." + path.name)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
           "-i", str(path), "-map", "0", "-c", "copy"]
    for i, off in shifts.items():
        cmd += [f"-bsf:{i}", f"setts=ts=PTS-{off}/TB"]
    for st in streams:                      # keep default/forced/... as they are
        flags = [k for k, v in (st.get("disposition") or {}).items() if v == 1]
        cmd += [f"-disposition:{st['index']}", "+".join(flags) or "0"]
    try:
        subprocess.run(cmd + [str(tmp)], check=True)
        d = file_duration(tmp)
        if not d or d > vdur + 60:
            raise RuntimeError(f"result still {d}s long, original left alone")
        st = path.stat()                    # keep owner and permissions
        shutil.copymode(path, tmp)
        try:
            os.chown(tmp, st.st_uid, st.st_gid)
        except OSError:
            pass
        os.replace(tmp, path)               # atomic: the original is never half written
    finally:
        tmp.unlink(missing_ok=True)


def main():
    dry = "--dry-run" in sys.argv[1:]
    if any(a not in ("--dry-run",) for a in sys.argv[1:]):
        sys.exit(__doc__)
    # file names as raw bytes: UTF-8 and Latin-1 names (Samba) both work
    sys.stdout.reconfigure(errors="surrogateescape")
    sys.stderr.reconfigure(errors="surrogateescape")
    rc = 0
    for line in sys.stdin.buffer:
        name = os.fsdecode(line.rstrip(b"\r\n"))
        if not name.strip():
            continue
        path = Path(name)
        try:
            vdur, streams, shifts = check(path)
            if not shifts:
                print(f"OK {name}", flush=True)
            elif dry:
                print(f"NEEDFIX {name}", flush=True)
            else:
                fix(path, vdur, streams, shifts)
                print(f"FIXED {name}", flush=True)
        except Exception as e:
            print(f"ERROR {name}: {e}", file=sys.stderr, flush=True)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
