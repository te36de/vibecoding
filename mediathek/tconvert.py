#!/usr/bin/env python3
# ============================================================================
# tconvert.py -- CHANGELOG
# ----------------------------------------------------------------------------
# Version 4
#   - New names F<number>.<title>.<SssEee>: SssEee as TheTVDB numbers the
#     episode (year seasons for Tatort, seasons 1, 2, 3 ... for Polizeiruf
#     110, S00Enn for episodes without number), so Kodi recognises the files.
#   - Episodes without number get the number of the episode aired before
#     them + a, b, c ...: Polizeiruf u3 -> F0082a (was F0003u); Tatort
#     s2e168a stays F0168a.
#   - epdata.xml titlepart 1, 2 becomes part of the title: _Teil_1 (was .1).
#   - Default epdata.xml is now /usr/local/claude/etc/epdata.xml.
#
# Version 3
#   - Renamed from tconvert to tconvert.py like the other scripts.
#
# Version 2
#   - Command selfupdate. Version numbers are now integers.
#
# Version 1
#   - First version. Hard links a directory of TV episode recordings to
#     useful names in .out, based on epdata.xml. Commands dry and doit.
# ============================================================================
#
# Run it inside the directory of a series, e.g. Tatort or Tatort.1970:
#
#   tconvert.py dry     show what would be done, change nothing
#   tconvert.py doit    create the hard links in ./.out
#   tconvert.py selfupdate [--yes]   update this script from GitHub
#
# "Koeln/Verdammt S2008E02-thumb.jpg"  ->  ".out/F0687.Verdammt.S2008E02-thumb.jpg"
#
# Only needs the Python 3 standard library. See "Rules" below for details.
#
# Rules
#   Series     Name of the current directory without a trailing year
#              (Tatort.1970 -> Tatort), compared with the series in epdata.xml,
#              ignoring case, spaces and punctuation ("Polizeiruf 110").
#   Recording  *.mp4 named "title SyyyyEnn", nn = n-th episode first shown in
#              year yyyy. (SssEee works for series with seasons in epdata.xml.)
#              All files starting with the name of the recording belong to it
#              and keep their ending: .mp4 .nfo -thumb.jpg .mp4-DELETE ...
#              Hidden files and directories (.actors, .out) are ignored.
#   New name   F<4 digit episode>.<title>.<SssEee>[.<variant>]<ending>
#              Title is from epdata.xml, titlepart 1, 2 ... as _Teil_1 ...
#              Spaces and - . : ? etc. become _, multiple _ become one.
#              Episodes without number get the number of the episode aired
#              before them + a, b ...: Polizeiruf u3 -> F0082a, Tatort s2e168a
#              -> F0168a. SssEee is TheTVDB's numbering: season/seasonepisode
#              from epdata.xml, else year + n-th episode of the year
#              (Polizeiruf 110: n-th year with episodes), S00Enn for episodes
#              without number.
#   Variant    CH for Swiss German, v2, v3 ... for further copies of an episode.
#   Safety     Originals are never changed, existing files never overwritten.

import collections
import difflib
import os
import re
import shutil
import sys
import unicodedata
import xml.etree.ElementTree as ET

VERSION = 4
UPDATE_URL = "https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/tconvert.py"
EPDATA = "/usr/local/claude/etc/epdata.xml"
# series TheTVDB numbers 1, 2, 3 ... (n-th year with episodes) instead of by year
ORDINAL_SEASONS = {"polizeiruf110"}
OUT = b".out"
MEDIA = ".mp4"

USAGE = """tconvert.py version %s - hard link TV recordings to episode names in .out

usage: tconvert.py dry  [--epdata FILE]   only check and report
       tconvert.py doit [--epdata FILE]   create hard links in ./.out
       tconvert.py selfupdate [--yes]     update this script from GitHub

Run inside the series directory, e.g. Tatort or Tatort.1970.
Default episode data: %s""" % (VERSION, EPDATA)

MONTHS = {"jan": 1, "feb": 2, "mär": 3, "mar": 3, "apr": 4, "mai": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dez": 12}


def die(msg):
    sys.exit("tconvert.py: " + msg)


def decode(b):
    """File names and epdata.xml may be UTF-8 or Latin-1."""
    try:
        s = b.decode("utf-8")
    except UnicodeDecodeError:
        s = b.decode("latin-1")
    return unicodedata.normalize("NFC", s)


def key(s):
    """Reduce a title to what matters for comparing it."""
    s = unicodedata.normalize("NFKD", s.casefold())
    return re.sub(r"[^a-z0-9]", "", s)


# ---------------------------------------------------------------- epdata.xml

class Episode:
    pass


def parse_date(s):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", s)
    if m:
        return m.group(0)
    # "24. März 2008 (Das Erste) 13. Jan. 2008 (SF)": first date counts
    m = re.search(r"(\d{1,2})\. *([A-Za-zä]{3})\S* +(\d{4})", s)
    if m and m.group(2).lower() in MONTHS:
        return "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(2).lower()],
                                 int(m.group(1)))
    return ""


def load_series(path, dirname):
    try:
        with open(path, "rb") as f:
            text = decode(f.read())
    except OSError as e:
        die("cannot read episode data: %s" % e)
    # The header claims iso-8859-1 although the file is UTF-8: ignore it
    text = re.sub(r"^﻿?\s*<\?xml.*?\?>", "", text, flags=re.S)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        die("cannot parse %s: %s" % (path, e))

    names = [dirname, re.sub(r"[ ._(-]+(19|20)\d\d\)?$", "", dirname)]
    for name in names:
        for s in root:
            if key(name) and key(s.tag) == key(name):
                return s.tag, load_episodes(s, key(s.tag) in ORDINAL_SEASONS)
    die('directory "%s" does not match any series in %s\nKnown series: %s' %
        (dirname, path, ", ".join(s.tag for s in root)))


def load_episodes(series, ordinal=False):
    eps = []
    for x in series:
        e = Episode()
        e.id = x.get("episode") or x.get("name") or ""
        e.title = x.get("title") or ""
        e.part = x.get("titlepart") or ""
        e.date = parse_date(x.get("airdate") or "")
        e.year = e.date[:4]
        e.main = bool(re.match(r"\d+[a-z]?$", e.id))
        e.season = x.get("season") or ""
        e.seasonep = x.get("seasonepisode") or ""
        eps.append(e)

    number(eps, ordinal)
    return eps


def number(eps, ordinal=False):
    """e.num (F number without F), e.se (TheTVDB SssEee) and e.fulltitle:
    - id starting with a digit: at least 4 digits + its letters (184a)
    - other ids (u3, s2e168a): number of the numbered episode aired last
      before it + a, b, c ... (u3 -> 0082a)
    - SssEee: season/seasonepisode from epdata.xml if given, else the year
      and the n-th numbered episode of that year by airdate (ordinal series:
      S<n-th year with episodes>); ids not starting with a digit: S00E<n-th
      of them by airdate>
    - titlepart 1, 2 ... becomes " Teil 1" ..., other titleparts (years) are
      appended as they are"""
    for e in eps:
        e.fulltitle = e.title + ((" Teil " if re.fullmatch(r"\d{1,2}", e.part) else " ") + e.part
                                 if e.part else "")
        e.se = ""
    numbered = [e for e in eps if re.match(r"\d", e.id)]
    for e in numbered:
        m = re.match(r"(\d+)(.*)", e.id)
        e.num = "%04d%s" % (int(m.group(1)), re.sub(r"\W", "", m.group(2)).lower())
    used = {e.num for e in numbered}
    dated = sorted((e for e in numbered if e.date), key=lambda e: (e.date, e.num))
    for e in sorted((e for e in eps if not re.match(r"\d", e.id)),
                    key=lambda e: e.date or "9999"):
        prior = [n for n in dated if e.date and n.date <= e.date]
        base = "%04d" % int(re.match(r"\d+", prior[-1].id).group()) if prior else "0000"
        e.num = next(base + c for c in "abcdefghijklmnopqrstuvwxyz" if base + c not in used)
        used.add(e.num)
    years = sorted({e.year for e in dated})
    count = collections.Counter()
    for e in dated:
        if e.season.isdigit() and e.seasonep.isdigit():
            continue
        count[e.year] += 1
        e.se = ("S%02dE%02d" % (years.index(e.year) + 1, count[e.year]) if ordinal
                else "S%sE%02d" % (e.year, count[e.year]))
    for e in eps:
        if e.season.isdigit() and e.seasonep.isdigit():
            e.se = "S%02dE%02d" % (int(e.season), int(e.seasonep))
    specials = sorted((e for e in eps if not re.match(r"\d", e.id) and e.date and not e.se),
                      key=lambda e: e.date)
    for i, e in enumerate(specials, 1):
        e.se = "S00E%02d" % i


def clean_title(s):
    """Title as used in file names."""
    s = re.sub(r"[^\w,!'+&()°]", "_", unicodedata.normalize("NFC", s))
    return re.sub(r"_+", "_", s).strip("_")


# ---------------------------------------------------------------- recordings

class Recording:
    pass


NAME_RE = re.compile(r"(.*?)[ ._]+S(\d+)E(\d+)(.*)$", re.S)


def scan():
    """Returns recordings, files without recording, charset of file names."""
    recs, stray = [], []
    votes = collections.Counter()
    for d, dirs, files in os.walk(b"."):
        dirs[:] = sorted(x for x in dirs if not x.startswith(b"."))
        files = sorted(x for x in files if not x.startswith(b"."))
        for f in files + dirs:
            try:
                if len(f.decode("utf-8")) != len(f):
                    votes["utf-8"] += 1
            except UnicodeDecodeError:
                votes["latin-1"] += 1
        media = MEDIA.encode()
        stems = {f[:-len(media)]: [] for f in files if f.endswith(media)}
        for f in files:
            # longest match: "X S2023E16-CH.mp4" is not part of "X S2023E16"
            best = max((s for s in stems
                        if f.startswith(s) and f[len(s):len(s) + 1] in b".-"
                        and len(f) > len(s)), key=len, default=None)
            if best is not None:
                stems[best].append(f[len(best):])
            elif NAME_RE.match(decode(f)):
                stray.append(os.path.join(d, f))
        for s in sorted(stems):
            r = Recording()
            r.dir, r.stem, r.endings = d, s, stems[s]
            r.path = decode(os.path.join(d, s)) + MEDIA
            r.ep = r.error = r.how = None
            r.variant = ""
            m = NAME_RE.match(decode(s))
            if m:
                r.title, r.season = m.group(1), m.group(2)
                r.number, rest = int(m.group(3)), m.group(4)
                t = re.match(r"(.*)[- _(]+(?:Schwi?y?i?z\w*d[uü]tsch)\)?$",
                             r.title, re.I)
                if t:
                    r.title, r.variant = t.group(1), "CH"
                if rest:
                    v = clean_title(rest)
                    r.variant = ".".join(x for x in (r.variant, v) if x)
            else:
                r.error = 'no "title SyyyyEnn" in name'
            recs.append(r)
    charset = "latin-1" if votes["latin-1"] > votes["utf-8"] else "utf-8"
    return recs, stray, charset


def identify(recs, eps):
    """Find the episode for each recording from number and title."""
    by_number, by_title = {}, collections.defaultdict(list)
    count = collections.Counter()
    for e in sorted((e for e in eps if e.main and e.year),
                    key=lambda e: (e.date, e.num)):
        count[e.year] += 1
        by_number[e.year, count[e.year]] = e
    for e in eps:
        if e.season.isdigit() and e.seasonep.isdigit():
            by_number.setdefault((str(int(e.season)), int(e.seasonep)), e)
        if e.title:
            by_title[key(e.title)].append(e)
            if e.part:
                by_title[key(e.title + e.part)].append(e)

    agree, differ = collections.Counter(), collections.Counter()
    for r in recs:
        if r.error:
            continue
        season = str(int(r.season))
        r.cand = by_number.get((season, r.number))
        same = [e for e in by_title[key(r.title)]
                if e.year == season or e.season == season]
        if r.cand in same:
            r.ep, r.how = r.cand, "both"
            agree[season] += 1
        elif len(same) == 1:
            r.ep, r.how = same[0], "title"
            differ[season] += 1

    # Title unknown: trust the number if the title is at least similar, or if
    # the numbering of that year is confirmed by its other recordings.
    for r in recs:
        if r.error or r.ep:
            continue
        season = str(int(r.season))
        if r.cand is None:
            r.error = "no episode S%sE%02d and no such title in that year" % (
                season, r.number)
        elif (similar(r.title, r.cand.title) >= 0.75
              or (agree[season] >= 3 and not differ[season])):
            r.ep, r.how = r.cand, "number"
        else:
            r.error = 'title does not fit: number says %s "%s"' % (
                r.cand.num, r.cand.title)


def similar(a, b):
    return difflib.SequenceMatcher(None, key(a), key(b)).ratio()


def name_all(recs):
    """Set r.new, the new name without ending."""
    groups = collections.defaultdict(list)
    for r in recs:
        if r.ep:
            groups[r.ep.num, r.variant].append(r)
    for (num, variant), g in groups.items():
        # best matching title is the main copy, others are v2, v3 ...
        g.sort(key=lambda r: (-similar(r.title, r.ep.title), r.path))
        for i, r in enumerate(g):
            parts = ["F" + num, clean_title(r.ep.fulltitle), r.ep.se, variant,
                     "v%d" % (i + 1) if i else ""]
            r.new = ".".join(p for p in parts if p)
            r.copy = i > 0


def encode_name(s, charset):
    try:
        return s.encode(charset)
    except UnicodeEncodeError:      # not in Latin-1: use the base letter
        return "".join(
            c if ord(c) < 256 else
            unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode()
            or "_" for c in s).encode(charset)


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


# ---------------------------------------------------------------- main

def main():
    sys.stdout.reconfigure(errors="backslashreplace")
    args, epdata = sys.argv[1:], EPDATA
    if args in (["selfupdate"], ["selfupdate", "--yes"]):
        return selfupdate("--yes" in args)
    if args == ["--version"]:
        print("tconvert.py version %d" % VERSION)
        return 0
    if "--epdata" in args:
        i = args.index("--epdata")
        if i + 1 >= len(args):
            die("--epdata needs a file name")
        epdata = args[i + 1]
        del args[i:i + 2]
    if args in (["-h"], ["--help"]):
        print(USAGE)
        return 0
    if args not in (["dry"], ["doit"]):
        print(USAGE, file=sys.stderr)
        return 2
    doit = args == ["doit"]

    dirname = decode(os.path.basename(os.getcwdb()))
    series, eps = load_series(epdata, dirname)
    recs, stray, charset = scan()
    identify(recs, eps)
    name_all(recs)
    good = sorted((r for r in recs if r.ep), key=lambda r: (r.ep.num, r.new))
    bad = [r for r in recs if r.error]

    # Plan: new file name -> original file
    plan, clash = {}, []
    for r in good:
        for end in r.endings:
            new = encode_name(r.new, charset) + end
            src = os.path.join(r.dir, r.stem + end)
            if new in plan:
                clash.append((src, "same new name as " + decode(plan[new])))
            else:
                plan[new] = src

    # Compare with what is already in .out
    todo, present = [], 0
    old = set(os.listdir(OUT)) if os.path.isdir(OUT) else set()
    for new, src in plan.items():
        dst = os.path.join(OUT, new)
        if not os.path.lexists(dst):
            todo.append((src, dst))
        elif os.path.exists(dst) and os.path.samefile(src, dst):
            present += 1
        else:
            clash.append((src, "different file exists: " + decode(dst)))
    obsolete = sorted(old - set(plan))

    made = 0
    if doit and todo:
        try:
            os.makedirs(OUT, exist_ok=True)
        except OSError as e:
            die("cannot create .out: %s" % e)
        for src, dst in todo:
            try:
                os.link(os.path.realpath(src), dst)
                made += 1
            except OSError as e:
                clash.append((src, "link failed: %s" % e.strerror))

    # ---- report
    line = "-" * 78
    width = min(60, max((len(r.new) + len(MEDIA) for r in good), default=0))
    for r in good:
        print("%-*s  %s" % (width, r.new + MEDIA, r.path))

    print(line)
    notes = [r for r in good if r.how != "both"]
    for r in notes:
        print('CHECK  %s  matched by %s only, epdata: %s "%s"' % (
            r.path, r.how, r.ep.num, r.ep.title))
    for r in bad:
        print("ERROR  %s  %s" % (r.path, r.error))
    for f in stray:
        print("ERROR  %s  no matching %s file" % (decode(f), MEDIA))
    for f, why in clash:
        print("ERROR  %s  %s" % (decode(f), why))
    for f in obsolete:
        print("OLD    .out/%s  no longer matches an original" % decode(f))
    if not (notes or bad or stray or clash or obsolete):
        print("no errors")

    print(line)
    endings = collections.Counter(decode(e) for r in good for e in r.endings)
    have = {r.ep.num for r in good}
    stats = [
        ("series", "%s (%d episodes in epdata)" % (series, len(eps))),
        ("recordings", len(recs)),
        ("  identified", len(good)),
        ("    by number and title", sum(r.how == "both" for r in good)),
        ("    by number only", sum(r.how == "number" for r in good)),
        ("    by title only", sum(r.how == "title" for r in good)),
        ("  not identified", len(bad)),
        ("different episodes", len(have)),
        ("  additional versions", len(good) - len(have)),
        ("  epdata episodes not here", len(eps) - len(have)),
        ("files to link", len(plan)),
    ]
    stats += [("  *" + e, n) for e, n in endings.most_common()]
    stats.append(("already in .out", present))
    stats.append(("links created", made) if doit
                 else ("links doit would create", len(todo)))
    stats.append(("files with errors", len(stray) + len(clash)))
    if obsolete:
        stats.append(("old files in .out", len(obsolete)))
    for k, v in stats:
        print("%-28s %s" % (k, v))
    return 1 if bad or stray or clash else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        sys.exit(1)

# ---------------------------------------------------------------- prompts
#
# Prompts to reproduce this script
#
#  1. Write a Python script "tconvert.py" (standard library only). It works in a
#     directory of TV recordings named "<subdir>/<title> SyyyyEnn.mp4" with
#     metadata files starting with the same name (.nfo, -thumb.jpg,
#     -mediainfo.xml, .mp4-DELETE). yyyy is the year, nn the n-th episode first
#     shown that year. Hard link every recording and all files belonging to it
#     into the flat directory .out under new names. Keep the endings.
#  2. Episode data is in /usr/local/media/etc/epdata.xml and must be used as it
#     is: its header says iso-8859-1 but the content is UTF-8. Two air dates
#     are free German text, some episode ids are like 1347a, s2e168a or u3.
#  3. New names: Fxxxx.title, xxxx = four digit episode number (also for
#     special episodes: F1347a, F0168a), title from epdata.xml. Non-title
#     elements (part number, CH for Swiss German, v2 for a second copy) are
#     separated by ".". Spaces, "-", "." and other special characters in the
#     title become "_", multiple "_" become a single one.
#  4. Find the series from the current directory, e.g. Tatort or Tatort.1970
#     for Tatort, also for other series such as Polizeiruf 110.
#  5. Command dry only checks and prints one line per episode (new name, then
#     original name), a horizontal line, files with errors, a horizontal line
#     and summary statistics. Command doit also creates .out with the links.
#  6. Add a changelog comment at the top (numeric versions, VERSION constant)
#     and this prompt list at the end, and keep both updated with every new
#     version. Command "selfupdate [--yes]" as in the other scripts in
#     mediathek/: fetch https://raw.githubusercontent.com/te36de/vibecoding/
#     main/mediathek/tconvert.py (plain raw URL, no GitHub API), compare VERSION,
#     show the changelog entries of newer versions, check that the file
#     compiles, ask (or --yes; no terminal -> refuse), keep the old file as
#     tconvert.py.v<N> and replace atomically.
