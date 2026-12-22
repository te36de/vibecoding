#!/usr/bin/env python3
# ============================================================================
# mttool.py -- CHANGELOG
# ----------------------------------------------------------------------------
# Version 84
#   - The gap between two requests / yt-dlp runs to zdf.de (HOST_GAP) is 1 s
#     instead of 3 s, too (a try; back to 3 if ZDF answers HTTP 429 again).
#
# Version 83
#   - yt-dlp's --sleep-requests for zdf.de URLs is 1 s instead of 3 s
#     (YTDLP_SLEEP); the gap between two mttool.py requests / yt-dlp runs
#     to zdf.de stays 3 s (HOST_GAP).
#
# Version 82
#   - --720p for the download commands: video at most 1280x720 and H.264
#     (avc1) preferred over HEVC, unless --prefer-codec / --max-height say
#     otherwise; if no format fits, the smallest one is taken with a warning.
#
# Version 81
#   - FAILED / warning messages say who failed: "yt-dlp failed: URL not
#     supported by yt-dlp (URL)", "ffmpeg failed (exit status 1; its messages
#     are above)", "mttool.py: ..." / "mttool.py error: <Type>: ...".
#   - ARD film pages (https://www.ardmediathek.de/film/<slug>/<id>, which
#     yt-dlp does not support) work: as index page they list their video,
#     as download argument they are replaced by it (AD/DGS versions skipped).
#
# Version 80
#   - A "movie" whose Mediathek title ends in "(2023)" gets a note (list-title,
#     else only with --debug): "note: 'Title (2023)' (URL): title ends in
#     (2023), probably a series episode (series not recognized)" - ARD marks
#     repeated episode titles of a series that way.
#
# Version 79
#   - Movies (not episodes, not epdata.xml episodes) are named
#     <name>.<production year>.mkv (Ghostbusters_-_Frozen_Empire.2024.mkv)
#     when the year is known and the name does not already end with it; the
#     name without the year counts as an older name (existing files are
#     renamed like other renames).
#   - --debug prints "debug: <name> - year 2024 from description|ZDF movie
#     page|stored" or "debug: <name> - no year found (none)" once per video.
#
# Version 78
#   - .nfo files get <year>, the production year: from the description's
#     first words ("Spielfilm USA 2024", "Fernsehfilm Deutschland 2005"),
#     else for ZDF movies the movie page's productionPeriod (e.g. Ghostbusters
#     - Frozen Empire: 2024). Stored as meta "production_year"; added to
#     existing .nfo files (with stored data) by the metadata commands.
#
# Version 77
#   - list-title prefixes each name with where the video is (ARD, ZDF,
#     ARTE) and whose it is if different: ZDF/ARD and ZDF/ARTE for ZDF's
#     copies (ids page-video-ard-..., page-video-artede-...), ARD/ZDF etc.
#     for partner zdf/arte/3sat/... in ARD URLs. For spotting duplicates.
#
# Version 76
#   - ZDF https://www.zdf.de/filme listing remembers which play URL each
#     /filme/...-movie-NNN page leads to (state "zdf_movies"), so a refresh
#     only fetches the sitemap and the pages of new movies (entries of
#     movies gone from the sitemap are dropped; pages without a video are
#     not remembered and tried again).
#
# Version 75
#   - No parallel fetching any more (PARALLEL = 1): ZDF blocked bursts of
#     requests (HTTP 429 for minutes).
#   - At least 3 s between two requests to zdf.de hosts (HOST_GAP), for
#     page fetches, images and yt-dlp runs; yt-dlp also gets
#     --sleep-requests 3 for zdf.de URLs.
#   - --debug (anywhere on the command line): one stderr line per server
#     request: "debug 2026-12-21 22:50:01.123 http|http (image)|http HEAD|
#     yt-dlp: URL".
#
# Version 74
#   - Page fetches wait and retry on HTTP 429/503 (Too Many Requests): Retry-
#     After or 5, 10, 20 ... s (max 120 s, 6 tries), all threads pause for
#     that host ("note: www.zdf.de: HTTP 429, waiting 10 s").
#   - A failed availability lookup is no longer stored as "no dates" (it is
#     tried again on the next run); empty "avail" stored by versions 69-73
#     is fetched once more.
#
# Version 73
#   - fixes version 72, which did not start (syntax error).
#
# Version 72
#   - ZDF movies (/play|video/filme/...) and videos of ZDF's collections of
#     ARD/ARTE content (/serien/collection-index-page-...) are no longer
#     named or described as episodes: the season/episode yt-dlp reports for
#     them is ZDF's year + running number (e.g. S2026E237), not an episode.
#
# Version 71
#   - epdata matching also understands Mediathek titles with the series name
#     at the end ("Das goldene Ei – Donna Leon") or with a number after it
#     ("Donna Leon (20) – Reiches Erbe", also the typo "Donna Leon 82) – …";
#     the number only helps when several episodes share a title).
#
# Version 70
#   - ZDF https://www.zdf.de/filme as index page: the page itself has no
#     movie links (built in the browser from api.zdf.de), so the movies come
#     from ZDF's Mediathek sitemap (mediathek-sitemap.xml and its parts):
#     all /filme/<slug>-movie-NNN pages (about 330), resolved to play URLs
#     like other ZDF movie pages; /video/filme/... (film series) left out.
#
# Version 69
#   - ARD: new <mediathekbroadcast> (and "avail"), the TV broadcast the
#     Mediathek release belongs to (item API broadcastedOn; usually ~48 h
#     after the video appears). ARD <mediathekfrom> is now when a listing of
#     this script first saw the video ("added", as UTC), as ARD has no
#     online-since date (its other date, also yt-dlp's timestamp, is an
#     older broadcast). Stored "avail" of older versions is fetched again
#     (info, metadata commands); availability tags in existing .nfo files
#     are replaced when they differ. info shows "broadcast …" for new ones.
#
# Version 68
#   - File name arguments (download*, ignore) also match videos not yet
#     downloaded, by the name they would get (as info lists them, from the
#     stored .nfo data).
#
# Version 67
#   - download, download-metadata, download-all: an argument (or stdin line)
#     not starting with http(s):// is a file name (.mkv/.nfo or without
#     extension, path allowed): its URL comes from the state file (file, .nfo
#     or shared .id base name; all videos of a shared name), else from the
#     .nfo's <mediathekurl>; unknown names: error, skipped.
#
# Version 66
#   - Messages about a video name it first, the URL in parentheses at the end:
#     "new episode: Title (URL)", "removed from the Mediathek: FILE (URL)",
#     "=== [n] Title (URL)", "FAILED: Title (URL): …", info warnings, expiry
#     diagnostics (file name if downloaded, else the listed/stored title;
#     just the URL if neither is known).
#
# Version 65
#   - ARD listings without the API (page + yt-dlp fallback) also keep the
#     titles yt-dlp lists, for "URL (title)" messages.
#
# Version 64
#   - yt-dlp errors quoted in messages lose "ERROR: [Extractor] <id>: " and
#     "(caused by ...)": "warning: URL (title): Unable to download JSON
#     metadata: HTTP Error 404: Not Found".
#
# Version 63
#   - The title an index page lists for a video (ARD, ARTE) is kept in the
#     state file ("list_title") and shown with the URL in messages: the
#     "=== [n] URL (title)" lines of the download commands, info's fetch
#     warnings ("warning: URL (title): error"), expiry diagnostics and info
#     entries without other data.
#
# Version 62
#   - State file renamed to .mttool.json; an old .mediathek_mkv.json in the
#     current directory is renamed when found (warning if both exist).
#   - The state file keeps all .nfo data of each video ("meta": the yt-dlp
#     fields, "avail": availability dates), stored by info, downloads and
#     the metadata commands; .nfo files are written from it (only images and
#     the series page are fetched; --refresh/--force ask yt-dlp again);
#     list-title uses it instead of yt-dlp.
#   - Episode status new/current/expired: never seen videos are "new";
#     only "info --update" makes them "current"; a video no longer listed
#     on any index page becomes "expired" if its end date has passed, else
#     yt-dlp is asked (still there: stays, re-checked on later listings;
#     gone: expired) with a diagnostic line.
#   - New command info (uses 00from.txt only): creates the state file with
#     all .nfo data if missing; --refresh lists the pages again and fetches
#     data of new videos only; --update moves new -> current. Prints the
#     stored listing summaries, counts (new/current/expired, ignored,
#     numbered, downloaded), then the new episodes, those expiring within
#     48 hours, expired but downloaded ones ([mkv:… nfo:… images:N]) and
#     untracked .mkv files.
#   - Help texts name ARD/ZDF/ARTE instead of only ZDF.
#
# Version 61
#   - renamed from mediathek_mkv.py to mttool.py (GitHub path
#     mediathek/mttool.py, selfupdate fetches that). The state file keeps its
#     name .mediathek_mkv.json so existing directories keep working.
#
# Version 60
#   - .nfo files get when the video is available in the Mediathek:
#     <mediathekfrom> (online since), <mediathekuntil> (online until) and,
#     ARD only, <mediathekloginonlyuntil> (before that only for signed-in
#     users). ARD: item API (earlier of mediaCollection meta
#     broadcastedOnDateTime and broadcastedOn; availableTo; loginOnlyUntil);
#     ZDF: page uploadDate/expires; ARTE: player config rights begin/end.
#     Added to existing .nfo files (like <mediathekurl>) when the metadata
#     commands pass them.
#
# Version 59
#   - download FILE.nfo (also .nfo lines on stdin) downloads the video(s)
#     of its <mediathekurl> (all of them for multi-episode .nfo files);
#     error if the .nfo has none.
#
# Version 58
#   - list-* commands: an index URL that is a single video (ARD /video/...,
#     ZDF /play|video/<section>/<parent>/<video>, ARTE /videos/<programme
#     id>) is listed as just that video (e.g. a movie in 00from.txt);
#     something that is no http(s) URL stops with an error naming it (was a
#     Python traceback "unknown url type").
#
# Version 57
#   - ARD collections containing another collection (teaser type
#     "compilation", e.g. "Blohm und Eden | München" in "Polizeiruf
#     110-Folgen mit Eyckhoff | München"): its videos are listed instead of
#     the link to it ("ard: + sub-collection <title> [n]"), which was taken
#     for a video (yt-dlp: HTTP Error 404).
#
# Version 56
#   - ARD collections: the video id is taken from the teaser's link target
#     (urlId/id), not the teaser id, which in some collections is
#     "<collection id>:<number>" (yt-dlp: HTTP Error 400; e.g. "Polizeiruf
#     110-Folgen mit Böwe und König"). Also lets the same video found on
#     several index pages be listed once.
#
# Version 55
#   - 00from.txt may hold several index pages of the series, one per line;
#     list-* commands use all of them (also several URLs on the command
#     line): each page is listed, the videos are combined, each video once.
#     The first page is the series page for tvshow.nfo.
#
# Version 54
#   - --ov-lang is remembered in .mediathek_mkv.json ("settings": {"ov_lang"})
#     and used by later commands in that directory without --ov-lang; giving
#     --ov-lang again replaces it (not with --dry-run). Default still eng.
#
# Version 53
#   - ZDF and ARTE listings print the same summary line as ARD:
#     "zdf|arte: <title>: N videos listed; numbered: S seasons, E episodes;
#     X without number; skipped T trailers (--trailers), X extras (--extras)"
#     (ARTE: trailers only, then its sub-collections) instead of "series: N
#     episodes" / "arte: <title>; sub-collections: ...; N videos".
#
# Version 52
#   - Polizeiruf 110 (EPDATA_MIN_MINUTES, 42 min): in ARD lists, videos
#     shorter than that which epdata.xml does not know are dropped silently
#     (interviews, making-ofs, greetings ARD does not mark as extras; the
#     summary counts them); known ones shorter than that get a warning with
#     their URL.
#   - "note: ... no such title in epdata.xml" includes the video URL;
#     list-title prints each note directly before its file name.
#   - epdata.xml near-matches only for titles differing by at most 3 letters
#     ("Making-of: Mörderische Dorfgemeinschaft" is no longer taken for the
#     episode "Mörderische Dorfgemeinschaft").
#
# Version 51
#   - New command ignore URL|NAME: the video is never downloaded again and
#     skipped silently (no "seemingly deleted" warning). NAME is a file name
#     with or without .mkv. If its files exist, asks whether to delete them
#     (else they stay, no longer tracked). A URL never downloaded can be
#     ignored in advance. If it was one of several videos with the same name
#     and its files are gone, and only one other is left, that one loses its
#     .id<id> ending (MKV, .nfo, images). Ignored videos do not count as
#     having the same name.
#   - list-* commands without URL use the first URL in 00from.txt of the
#     current directory.
#
# Version 50
#   - Subtitle cues that start after the end of the video (credits the
#     Mediathek version does not contain) are dropped, not only those more
#     than 60 s after it; fix-subs accepts a result up to 2 minutes longer
#     than the video (the last cue may end a little later). Fixes "result
#     still 5257s long" for a film of 5196 s.
#
# Version 49
#   - Subtitles with stray cues before the programme start (e.g. two cues at
#     8:31, the rest from 10:00:00): the hours to subtract are now those
#     under which most cues fall within the video (not the first cue's), and
#     cues still outside the video are dropped (download, mtvdl-convert,
#     fix-subs). fix-subs: files whose subtitles reach beyond the video need
#     fixing; packets are moved with setts and dropped with noise=drop
#     (ffmpeg 6+), everything else copied.
#
# Version 48
#   - fix-subs reads the MKV names from stdin (find ... | mediathek_mkv.py
#     fix-subs [--dry-run]) and prints OK / NEEDFIX / FIXED <file>, as the
#     one-off fixsubs.py; UTF-8 and Latin-1 file names both work.
#
# Version 47
#   - fix-subs replaces the file by an atomic rename of the fixed copy
#     (owner and permissions kept) instead of copying it into the original:
#     no half-written file on a crash; other hard links keep the old file.
#
# Version 46
#   - Subtitles with a broadcast time code (ARD EBU-TT: first cue at
#     10:00:00) made MKVs look 11 hours long; players could not seek (jumped
#     back to the start). TTML documentStartOfProgramme is now subtracted,
#     and any subtitles starting after the end of the video are moved back
#     by whole hours (download and mtvdl-convert).
#   - New command fix-subs FILE.mkv... [--dry-run]: repairs such MKVs in
#     place (subtitle timestamps shifted, -c copy; written into the same
#     file so hard links stay valid); prints ok/fixed per file.
#
# Version 45
#   - .nfo files get <mediathekurl> with the video's Mediathek URL (Kodi
#     ignores unknown tags). Existing .nfo files of known videos get it added
#     in place by the metadata commands (list-download-metadata ...), without
#     yt-dlp; not if several URLs share that .nfo.
#
# Version 44
#   - New command purge NAME [--dry-run] [--yes]: deletes all files of the
#     download NAME (NAME.mkv, NAME.id<id>[.dup].mkv, their .nfo, -thumb,
#     -fanart ...; not other downloads whose name only starts with NAME) and
#     removes its URLs from .mediathek_mkv.json (the log is kept, "purged"
#     added), so the next list-download(-all) downloads them fresh. Asks
#     first unless --yes.
#
# Version 43
#   - Same name, several videos: the owner of the plain-named file is also
#     found when the file was renamed after downloading (epdata-rename); no
#     plain-named file stays: if the owner's .id<id> name exists already,
#     the plain one becomes .id<id>.dup (a duplicate to delete), if the
#     owner is unknown .id-unknown. Videos whose .id file exists while plain
#     files of their name are around are not skipped, so this is cleaned up.
#   - Downloads of videos sharing a name also write each one's .nfo and
#     images under its .id name (to compare them).
#
# Version 42
#   - --quiet-skip (list-download, list-download-metadata, list-download-all,
#     download, download-all, download-metadata): videos that are skipped
#     because their file/.nfo exists print nothing, not even their
#     "=== [n] URL" line; the final line counts them.
#
# Version 41
#   - ARD listing summary starts with the number of videos listed, then the
#     numbered ones ("ard: Tatort: 294 videos listed; numbered: 0 seasons,
#     0 episodes; 294 without number; skipped ...").
#
# Version 40
#   - Several videos with the same file name (ARD publishes some films under
#     two IDs, or two titles map to the same epdata episode) are no longer
#     skipped after the first: each is named <name>.id<yt-dlp id>.mkv (also
#     .nfo, -thumb ...), and a file already downloaded under the plain name
#     is renamed to its own id (its owner is the URL logged as downloading
#     it). .mediathek_mkv.json records yt-dlp's "id" and the plain name
#     ("base") per URL. Entries of earlier versions that share one file are
#     sorted out the same way on the next download/metadata run; the URL
#     that did not download the file gets its own download.
#   - epdata-rename keeps a .id<id> ending.
#
# Version 39
#   - New command download-all [URL]: like download (one URL, or URLs from
#     stdin), then download-metadata for the same URLs (.nfo and images
#     written where missing). Takes the download options and --series-url.
#
# Version 38
#   - list-title --url: print each file name with its video URL (tab
#     separated), e.g. to find the Mediathek page of a downloaded file.
#
# Version 37
#   - epdata-rename updated only one entry of .mediathek_mkv.json when ARD
#     has the same film under two URLs (both pointing to one file); the other
#     kept the old name and list-download then warned "seemingly deleted".
#     Now all entries follow, and epdata-rename (also --dry-run, to show)
#     repairs such entries from its "renamed" log.
#
# Version 36
#   - ARD: videos with "Pen&Paper" / "Pen & Paper" in the title (Tatort's
#     role-play videos) are extras, listed only with --extras.
#
# Version 35
#   - ARD collections (/sammlung/<slug>/<id>, e.g. "Alle Tatort-Folgen") are
#     listed via the page-gateway API (editorial page, 100 per page), so the
#     version rules apply there too: the "(klare Sprache)" copies were
#     downloaded before because the yt-dlp fallback had no titles. In
#     collections ARD's item types are ignored (it types real episodes like
#     "Dinge, die noch zu tun sind" as bonus content): only versions and
#     trailers by title are skipped, everything else is listed.
#   - The yt-dlp fallback checks the entry titles for versions, too.
#
# Version 34
#   - Videos are only skipped as versions or trailers when the word is a
#     separate part of the title: in brackets, or split off by - | : · at
#     its start or end ("Folge 3 (Audiodeskription)", "X - Trailer",
#     "Trailer: X"). Now also for Audiodeskription, (mit) Gebärdensprache,
#     Originalversion, OmU (ARD) and for ARTE trailers (was: "trailer"
#     anywhere in title or link). "Trailer Park Boys", "Original und
#     Fälschung" are kept. ARD season widgets "Staffel N mit
#     Audiodeskription" still mark all their videos as versions.
#   - URL slugs (ZDF, older ARD page method): trailer only as "trailer-..."
#     (not "trailerpark-..."), versions only at the end of the slug.
#
# Version 33
#   - ARD "Hörfassung" versions are recognised like "klare Sprache": only as
#     a separate part of the title (brackets, or split off by - | : at its
#     start or end; in URL slugs at the end).
#
# Version 32
#   - ARD "klare/leichte/einfache Sprache" and "mit ... Untertiteln" versions
#     are only recognised as a separate part of the title: in brackets, or
#     split off by - | : at its start or end (in URL slugs: at the end). An
#     episode called e.g. "Klare Sprache beim Mord" is listed again.
#
# Version 31
#   - epdata-rename lists the files it keeps unchanged (with the reason)
#     after its summary line instead of between the renames.
#
# Version 30
#   - Series in epdata.xml (episode lists from Wikipedia, default
#     /usr/local/claude/etc/epdata.xml, --epdata FILE, --no-epdata), e.g.
#     Tatort, Polizeiruf 110: files are named F<number>.<title>.<SssEee>,
#     e.g. F1000.Taxi_nach_Leipzig.S2016E32.mkv, title from epdata.xml,
#     SssEee as TheTVDB numbers it (Tatort: year seasons; Polizeiruf 110:
#     seasons 1, 2, 3 ...; episodes without number: S00Enn). Episodes without
#     number get the number aired before + a, b ... (Polizeiruf u3 ->
#     F0082a). The series is the Mediathek's or the directory's name.
#     Matching by title, then part, year (title or plot), air date and team
#     names in the plot; versions (klarer Sprache, Hörfassung, with
#     subtitles ...) and unmatched videos keep the Mediathek name.
#   - Their .nfo are Kodi episodes (season/episode, epdata title, airdate,
#     director, authors; Mediathek title as originaltitle, Mediathek date as
#     premiered) so the folder can be a TV show with "Local information only".
#   - New command epdata-rename [--dry-run]: renames earlier downloads in the
#     current directory (MKV, .nfo, -thumb ...) to the epdata names, using
#     their .nfo title and plot, converts the .nfo to episodes, updates
#     .mediathek_mkv.json and writes a basic tvshow.nfo if missing.
#   - ARD listing also skips "klarer Sprache" and "mit ... Untertiteln".
#
# Version 29
#   - ARD "klare Sprache" (also leichte/einfache Sprache) versions are
#     skipped like audio description (--variants) in any spelling: any
#     spacing/case in titles, and anywhere in the URL slug (not only at its
#     end, e.g. ...-klare-sprache-s01-e05) for the page-links fallback.
#
# Version 28
#   - ARD original versions ("Staffel N Originalversion", "... -
#     (Originalversion)", e.g. Sherlock): download adds the original audio
#     as first (default) audio track, before German. The OV is found via the
#     item API (show id) and the series' grouping page: same title without
#     the OV marker, else the same (Sxx/Eyy). Only its smallest stream is
#     downloaded (ARD muxes the same ~128k AAC into all variants) and only
#     its audio is used (video and the German subtitles are identical to the
#     German version's); skipped with a warning if its duration differs by
#     more than 2 s. ARD does not say which language: --ov-lang (default
#     eng); --no-ov to leave it out.
#   - Listing ARD series: OV items are no longer listed (only with
#     --variants); the summary counts them. list-validate: Sherlock (6).
#
# Version 27
#   - New command list-download-all INDEX_URL: list-download, then
#     list-download-metadata only for the episodes this run downloaded (new
#     ones); "no new episodes" otherwise. Takes the list-download options.
#   - mtvdl-convert: a trailing year in the directory name is ignored
#     ("Ostfriesenkrimis.2017", "... (2017)", "_2017"), and no note is printed
#     when the series found (e.g. from the tagline) equals the directory name.
#
# Version 26
#   - Image download retry warnings name the file being written
#     ("warning: Series.S02E03.Title-thumb (image): IncompleteRead(...)").
#
# Version 25
#   - Image downloads retry truncated transfers (IncompleteRead), timeouts
#     and server errors (4 tries, Content-Length checked).
#   - download-metadata/list-download-metadata: a failed episode image no
#     longer is just a warning: nothing is written for that episode (images
#     of it removed, no .nfo, not recorded in .mediathek_mkv.json), it counts
#     as failed in the final stats and the next run tries it again. Images
#     missing on the server (HTTP 4xx) stay a warning. A failed series image
#     also counts as failed; a newly written tvshow.nfo is then removed so
#     the next run does the series level again.
#
# Version 24
#   - ARD series are listed via the ARD page-gateway API (grouping page with
#     seasoned=true: one widget per season, paged), so all seasons of long
#     series are found (In aller Freundschaft: 29 seasons, 1155 episodes;
#     an episode published twice with the same number and title is listed
#     once).
#     Short show URLs like ardmediathek.de/inallerfreundschaft are resolved
#     via their first series link ("Zu den Staffeln"). No yt-dlp call for
#     the listing any more (old page links + yt-dlp method kept as fallback).
#   - ARD trailers (EXTRA_TRAILER) need --trailers, other ARD extras
#     (making-of, interviews, outtakes, bonus) now need --extras, AD/DGS
#     versions (incl. "Staffel N mit Audiodeskription") --variants.
#     Babylon Berlin validation: 49 episodes (making-of etc. are extras).
#   - list-validate: an entry may be a number = minimum episode count.
#
# Version 23
#   - Local state file .mediathek_mkv.json in the current directory: which
#     episode URLs each series URL lists, which file name each episode URL
#     maps to, and a log (series added, episode added/removed, downloaded,
#     metadata written, renamed). Updated by list-download,
#     list-download-metadata, download and download-metadata (atomic write,
#     saved after every episode). Episodes whose file (or .nfo) is known and
#     present are skipped without asking yt-dlp; known but missing files are
#     reported as "seemingly deleted" and not downloaded again; list-title
#     uses the known names. --refresh ignores the state and asks yt-dlp.
#
# Version 22
#   - mtvdl-convert: an episode of a recognised series without any number is
#     named Series.YYYY-MM-DD.Title.conv.mkv (broadcast date from <aired> or
#     the file name) and gets an <episodedetails> .nfo without season/episode
#     (previously only Title.conv.mkv).
#   - The new .nfo keeps the full mtv_dl broadcast time and the geo area
#     (MediathekView "country") in an XML comment, since Kodi has no field
#     for them.
#
# Version 21
#   - mtvdl-convert: "Folge: 728" (also "Folge.", "Folge #", "Folge -") is
#     recognised as a running episode number like "Folge 728".
#
# Version 20
#   - mtvdl-convert: a plot starting with a rerun marker before the episode
#     number ("WH Folge 694", "Wdh. Folge 12", "Wiederholung: Folge 3") also
#     gives the running episode number.
#
# Version 19
#   - mtvdl-convert: series with a running episode number but no season
#     ("Folge 739" in the title, or a plot that starts with it) become
#     S01E0739 (four digits); e.g. tagline "Ich trage einen großen Namen",
#     title "Zwei Selbständige", plot "Folge 739" ->
#     Ich_trage_einen_großen_Namen.S01E0739.Zwei_Selbständige.conv.mkv.
#   - A tagline that is a category ("Fernsehfilme und Serien - Serien") is
#     kept as <genre> in tvshow.nfo.
#
# Version 18
#   - mtvdl-convert names its output Series.SxxEyy[.Title].conv.mkv / .conv.nfo
#     so converted files are distinguishable and download, list-download and
#     list-download-metadata do not treat those episodes as already present.
#
# Version 17
#   - mtvdl-convert: the directory name is taken from $PWD (as seen in the
#     shell, also through a symlink) instead of the physical path; a note is
#     printed when the title does not start with the directory name.
#
# Version 16
#   - mtvdl-convert: series name from the current directory when the title
#     starts with it, compared loosely (case, blanks, "_", "-"): in
#     Diese_Drombuschs/ "Diese Drombuschs-Der falsche Weg (S04_E04)-0927145264"
#     -> Diese_Drombuschs.S04E04.Der_falsche_Weg.mkv. Trailing MediathekView
#     ids ("-0927145264") are removed from file names.
#
# Version 15
#   - mtvdl-convert also uses a same-named .xml/.ttml (EBU-TT-D, as ARD and
#     ZDF deliver it): muxed as coloured ASS before the SRT; if there is no
#     .srt, the SRT track is generated from the XML.
#
# Version 14
#   - New command mtvdl-convert FILE.mp4 ...: converts mtv_dl downloads
#     (with same-named .srt and .nfo if present) into
#     .out/Series.SxxEyy[.Episode_Title].mkv (MP4 video/audio copied, SRT
#     muxed, audio without language and the subtitle tagged deu; non UTF-8
#     SRT read as CP1252) and a Kodi <episodedetails> .nfo (title, showtitle,
#     season, episode, plot, year from "(YYYY)" in the plot, aired, studio,
#     mtv_dl hash as uniqueid) plus .out/tvshow.nfo if missing. Season and
#     episode from the .nfo title or the file name: "(k/M)", "(S01/E09)",
#     "Staffel N"; series from "Series - Episode", else the .nfo tagline
#     (MediathekView topic) unless it looks like a category. Only files in
#     the current directory are accepted; existing outputs are skipped;
#     sources are never changed; --dry-run.
#
# Version 13
#   - Kodi series metadata from the series page: tvshow.nfo now gets the
#     series synopsis (<plot>), fanart.* the series image and poster.* the
#     series poster where the site has one (ZDF: asset layouts, 16:9 up to
#     1920x1080, poster 1152x1296; ARD: og:description and the image service
#     at 1920 px; ARTE: player API description and og:image). Falls back to
#     episode images. list-download-metadata uses the index URL;
#     download-metadata finds the series page from the episode URL or takes
#     --series-url. A tvshow.nfo of version 12 (without plot) is upgraded,
#     including its images; --force rewrites series files too.
#
# Version 12
#   - New commands download-metadata [URL] (or URLs from stdin) and
#     list-download-metadata INDEX_URL: write Kodi metadata next to where the
#     MKV is or will be, without downloading video. Episodes:
#     <name>.nfo (<episodedetails>: title, showtitle, season, episode, plot,
#     runtime, mpaa, aired, studio, uniqueid) + <name>-thumb.jpg, and in the
#     folder tvshow.nfo, fanart.jpg, poster.jpg if missing. Movies:
#     <name>.nfo (<movie>) + <name>-poster / <name>-fanart. Images: largest
#     16:9 and largest portrait-like thumbnail; non JPEG/PNG converted to JPEG
#     with ffmpeg. Existing .nfo files are skipped unless --force; --dry-run.
#
# Version 11
#   - Video choice: at equal resolution HEVC (vcodec hev1.*, hvc1.*, ...) is
#     preferred over H.264 (avc1.*), then AV1, VP9; the codec now ranks
#     before fps. --prefer-codec (default hevc) accepts a family name
#     (hevc, avc1, av01, vp9) or a vcodec prefix.
#
# Version 10
#   - ARTE episodes with their own name (Twin Peaks Staffel 1/2): yt-dlp's
#     title is only the episode name, so series/season/episode now come from
#     ARTE's player config (api.arte.tv/api/player/v2/config/<lang>/<id>,
#     "Twin Peaks - Staffel 1 (1/8)"); file name e.g.
#     Twin_Peaks.S01E01.Das_Geheimnis_von_Twin_Peaks.mkv. Files named by
#     version 9 (episode name only) are renamed.
#   - The series name is only removed from an episode title where it stands
#     as a separate part ("Das Geheimnis von Twin Peaks" stays complete).
#
# Version 9
#   - Windows robustness: yt-dlp output is requested and read as UTF-8
#     (--encoding utf-8; Windows defaults to cp1252), and printing a title
#     the console cannot show no longer aborts (backslashreplace).
#
# Version 8
#   - New command selfupdate: fetches mediathek/mediathek_mkv.py from
#     github.com/te36de/vibecoding (main), compares VERSION, reports "ok" if
#     the running version is the latest, otherwise shows the changelog of the
#     newer versions and asks before replacing this file (--yes: no
#     question); the old file is kept as mediathek_mkv.py.v<old version>.
#
# Version 7
#   - list/list-title/list-download for ARTE collections
#     (arte.tv/<lang>/videos/RC-NNNNNN/...): episodes via ARTE's player API
#     (api.arte.tv/api/player/v2/playlist/<lang>/<RC>), including all season
#     sub-collections found on the page (recognised by programme-ID series
#     number or title; recommendations for other series are ignored), in
#     season/episode order; trailers only with --trailers.
#   - download: season/episode/series for ARTE from titles like
#     "Series - Staffel 2 (1/6)" or "Series (3/8)".
#   - list-validate: ARTE entries compared by programme ID; added Mix Tape,
#     Beforeigners (2 seasons) and Twin Peaks (Staffel 1, 2, The Return).
#
# Version 6
#   - Fix: list-download had lost its download options (--keep, --dry-run,
#     --prefer-codec, --max-height) and failed every download with
#     "'Namespace' object has no attribute 'keep'".
#
# Version 5
#   - File names: " | ", " · ", " • ", " – ", " — " are separators like
#     " - " and become "." ("Babylon Berlin | Making-of" ->
#     Babylon_Berlin.Making-of.mkv instead of Babylon_Berlin___Making-of.mkv);
#     files named by older versions are renamed.
#
# Version 4
#   - New command list-title: like list, but prints the MKV file names that
#     list-download would create (yt-dlp metadata only, no download); notes
#     on stderr when a file already exists or would be renamed.
#
# Version 3
#   - Episode filenames: the episode title is cleaned of the series name,
#     "Folge N", "Staffel N", "Episode N", "Season N", "S01E02" and "(3/8)";
#     if nothing remains (ARD: "Folge 1 · Staffel 2 | Babylon Berlin") the
#     name is just Series.SxxEyy.mkv. Files named by version 2 are renamed.
#
# Version 2
#   - list/list-download also for ARD Mediathek series pages
#     (ardmediathek.de/serie/<show>/staffel-N/<id>/N): yt-dlp's flat playlist
#     plus the videos linked from all season pages (yt-dlp misses specials);
#     episode numbers from the URL slug (-sNN-eNN), sorted; specials kept;
#     audio description / sign language versions (separate videos on ARD)
#     only with --variants; trailers only with --trailers.
#   - list-validate compares by video ID (last URL path component); added
#     Babylon Berlin (49 episodes + 3 specials).
#   - download: season/episode for ARD from the URL slug, series name from
#     the /video/<show>/ path when yt-dlp gives none.
#
# Version 1
#   Initial version.
#   - Commands: list, list-download, list-validate, download (URL or stdin);
#     no arguments -> usage.
#   - list: play URLs from ZDF collection/series pages (direct /video/ and
#     /play/ links, /filme/...-movie-NNN pages as fallback, trailers only with
#     --trailers). Series pages: all seasons via ?staffel=N, only videos with
#     season/episode numbers (extras with --extras), sorted by SxxEyy.
#   - list-validate: compares list output with stored expected URL sets
#     (order ignored); --print-current prints a new table.
#   - download: format analysis of "yt-dlp -J"; highest resolution video
#     (also progressive formats with muxed audio, e.g. ZDF 4K HEVC; only the
#     video stream is used), --max-height, --prefer-codec tie-break.
#   - All distinct audio tracks (best copy each, preferring the HLS master of
#     the video); track names from the HLS rendition name in the format_id.
#     Order: original language, German, other languages alphabetically; within
#     a language the plain track before audio description & co.
#     First audio track default, AD flagged visual_impaired.
#   - Subtitles via yt-dlp (handles HLS subtitle playlists); own parsers for
#     EBU-TT/TTML and WebVTT (STYLE ::cue classes, <c.color>, <i>) and SRT;
#     per language one ASS (colours, position, ZDF-like box) + one plain SRT;
#     same language order as audio, plain before SDH/forced; SDH flagged
#     hearing_impaired, forced flagged forced. Default subtitle: forced subs
#     of the default audio language, else German forced (ASS only).
#     Subtitles without cues are skipped with a warning.
#   - Output name: spaces -> "_", " - " -> "."; series episodes as
#     Series.SxxEyy.Episode_Title.mkv (numbers from yt-dlp or the ZDF page).
#     Existing results (also under older naming schemes, which get renamed)
#     are skipped.
#   - Work in ./.tmp/, result moved into place only after a successful mux.
# ============================================================================
"""Download an ARD/ZDF/ARTE Mediathek video via yt-dlp and build one MKV with:

  * the best video stream
  * every distinct audio track (best copy each), ordered:
      original language, German, other languages; plain track before AD
  * per subtitle language (same language order, original first):
      ASS (colours kept when an EBU-TT/TTML source exists) + SRT

Usage:
  mttool.py list INDEX_URL [--trailers] [--extras] [--variants]
                                                  print the play URLs of all videos
                                                  linked from a ZDF collection/series page,
                                                  an ARD series page or an ARTE collection
                                                  (RC-...) (all seasons, sorted SxxEyy)
  mttool.py list-title INDEX_URL [--url] [...]
                                                  print the file names list-download
                                                  would create (no download); --url: with
                                                  the video URL after a tab
  mttool.py list-download INDEX_URL [opts] download all of them
  mttool.py list-validate [--print-current]
                                                  run "list" on the built-in test pages
                                                  and compare with stored results
  mttool.py list-download-metadata INDEX_URL [--force] [--dry-run] [--quiet-skip]
  mttool.py list-download-all INDEX_URL [opts]
                                                  list-download, then metadata for the
                                                  episodes it downloaded
  mttool.py download-metadata [URL] [--force] [--dry-run]
                                                  write Kodi .nfo + image files next to
                                                  where the MKV is/will be (no video)
  mttool.py mtvdl-convert FILE.mp4 ... [--dry-run]
                                                  mtv_dl download (+ same-named .srt, .nfo)
                                                  -> .out/Series.SxxEyy.mkv + Kodi .nfo
  mttool.py epdata-rename [--dry-run] [--series NAME]
                                                  rename downloads in this directory to
                                                  F<nr>.<title>.<SssEee> from epdata.xml
  find DIR -name '*.mkv' | mttool.py fix-subs [--dry-run]
                                                  subtitles that start hours after the
                                                  video (broadcast time code) moved back;
                                                  prints OK / NEEDFIX / FIXED <file>
  mttool.py ignore URL|NAME                never download this video again, skip it
                                                  silently; asks whether to delete its files
  mttool.py purge NAME [--dry-run] [--yes] delete all files of download NAME (incl.
                                                  .id/.dup variants, .nfo, images), forget
                                                  it in .mttool.json (log kept)
  mttool.py selfupdate [--yes]             compare with the version on GitHub,
                                                  offer to replace this file if newer
  mttool.py download [URL] [opts]          download one URL; without URL read
                                                  URLs line by line from stdin
  mttool.py download-all [URL] [opts]      download, then write the Kodi .nfo +
                                                  images for each URL (if missing)
  opts: [-o OUT.mkv] [--info-json INFO.json] [--prefer-codec hevc] [--max-height N]
        [--keep] [--dry-run] [--quiet-skip] [--epdata FILE] [--no-epdata]
  (-o and --info-json only for a single download)

Existing results are skipped. Work happens in ./.tmp/, the finished MKV is
moved into place only after a successful mux.

Needs: python3 (stdlib only), yt-dlp, ffmpeg in PATH.
"""
VERSION = 84
UPDATE_URL = "https://raw.githubusercontent.com/te36de/vibecoding/main/mediathek/mttool.py"

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# ---------------------------------------------------------------- languages
ISO1 = {"de": "deu", "en": "eng", "fr": "fra", "es": "spa", "it": "ita", "nl": "nld",
        "pl": "pol", "tr": "tur", "ru": "rus", "ar": "ara", "da": "dan", "sv": "swe",
        "no": "nor", "fi": "fin", "pt": "por", "cs": "ces", "hu": "hun", "el": "ell",
        "ja": "jpn", "zh": "zho", "ko": "kor", "uk": "ukr"}
ISO2B = {"ger": "deu", "fre": "fra", "dut": "nld", "cze": "ces", "gre": "ell", "chi": "zho"}
LANG_NAME = {"deu": "Deutsch", "eng": "English", "fra": "Français", "spa": "Español",
             "ita": "Italiano", "nld": "Nederlands", "tur": "Türkçe", "pol": "Polski"}


def norm_lang(code):
    if not code:
        return "und"
    c = code.lower().replace("_", "-").split("-")[0]
    return ISO1.get(c) or ISO2B.get(c) or c


AD_RE = re.compile(r"audiodeskription|audio.?desc|h[öo]rfassung|\bAD\b", re.I)
ORIG_RE = re.compile(r"original|\bOV\b|\bOmU\b", re.I)


def audio_class(note, lang):
    """0 original, 1 German, 2 audio description, 3 other"""
    if AD_RE.search(note or ""):
        return 2
    if ORIG_RE.search(note or ""):
        return 0
    if lang == "deu":
        return 1
    return 3


# ---------------------------------------------------------------- selection
def num(x):
    return x if isinstance(x, (int, float)) else 0


def is_video(f):
    return f.get("vcodec") not in (None, "none")



CODEC_FAMILIES = {   # vcodec prefixes (lower case) as yt-dlp reports them
    "hevc": ("hev1", "hvc1", "hevc", "h265", "h.265", "dvh1", "dvhe"),
    "avc1": ("avc1", "avc3", "avc", "h264", "h.264"),
    "av01": ("av01", "av1"),
    "vp9": ("vp09", "vp9"),
}
CODEC_ORDER = ["hevc", "avc1", "av01", "vp9"]     # default preference, best first


def codec_rank(vcodec, prefer_codec):
    """higher is better: --prefer-codec first, then CODEC_ORDER"""
    v = (vcodec or "").lower()
    order = [prefer_codec.lower()] + [c for c in CODEC_ORDER if c != prefer_codec.lower()]
    for i, fam in enumerate(order):
        if v.startswith(CODEC_FAMILIES.get(fam, (fam,))):
            return len(order) - i
    return 0


def pick_video(formats, prefer_codec, max_height=None, max_width=None):
    """Highest resolution wins, even if only offered with muxed audio (ZDF's
    4K is a progressive HEVC mp4); only its video stream is used.
    Ties: codec (HEVC before H.264 before AV1/VP9, --prefer-codec first),
    fps, video-only, main version, bitrate."""
    vids = [f for f in formats if is_video(f)]
    if max_height or max_width:
        ok = [f for f in vids if (not max_height or num(f.get("height")) <= max_height)
              and (not max_width or num(f.get("width")) <= max_width)]
        if not ok:
            print(f"warning: no video format within {max_width or '-'}x{max_height or '-'}, "
                  "taking the smallest", file=sys.stderr)
            ok = [min(vids, key=lambda f: (num(f.get("height")), num(f.get("tbr"))))]
        vids = ok
    if not vids:
        sys.exit("no video formats found")

    def key(f):
        return (num(f.get("height")), codec_rank(f.get("vcodec"), prefer_codec),
                num(f.get("fps")), f.get("acodec") == "none",
                num(f.get("language_preference")), num(f.get("tbr")))
    return max(vids, key=key)


HLS_AUDIO_NAME = re.compile(r"audio_?\d*-(.+?)(?:-\d+)?$")


def track_label(f):
    """Name of the audio track. For HLS audio renditions yt-dlp puts the
    EXT-X-MEDIA NAME into the format_id (ZDF: hls-audio0-TV_Ton-11,
    ARTE: VOA-STA-audio_0-Deutsch__Audiodeskription_); format_note can be
    misleading there (ARTE puts the stream version into it)."""
    m = HLS_AUDIO_NAME.search(f.get("format_id") or "")
    if m:
        return re.sub(r"_+", " ", m.group(1)).strip()
    return f.get("format_note") or ""


def pick_audio(formats, video):
    aonly = [f for f in formats if f.get("vcodec") == "none" and f.get("acodec") != "none"]
    # no separate audio: fall back to formats with muxed audio
    pool = aonly or [f for f in formats if is_video(f) and f.get("acodec") not in (None, "none")]
    groups = {}
    for f in pool:
        lang = norm_lang(f.get("language"))
        groups.setdefault((lang, track_label(f)), []).append(f)

    vman = video.get("manifest_url")
    tracks = []
    for (lang, note), fs in groups.items():
        # prefer the rendition from the same HLS master as the video, then bitrate
        best = max(fs, key=lambda f: (f.get("manifest_url") == vman and vman is not None,
                                      num(f.get("abr")) or num(f.get("tbr")),
                                      num(f.get("height"))))
        tracks.append({"fmt": best, "lang": lang, "note": note,
                       "cls": audio_class(note, lang)})
    # language order: original language, German, then the rest alphabetically;
    # within one language the plain track comes before AD & co
    orig = next((t["lang"] for t in tracks if t["cls"] == 0), None)
    def lrank(lang):
        return (0 if lang == orig else 1 if lang == "deu" else 2, lang)
    tracks.sort(key=lambda t: (lrank(t["lang"]), t["cls"] == 2, t["cls"] != 0,
                               len(t["note"]), t["note"]))
    return tracks


def subtitle_plan(info, lang_order):
    subs = info.get("subtitles") or {}
    plan = []
    for key, entries in subs.items():
        if key == "live_chat":
            continue
        lang = norm_lang(key)
        by_ext = {}
        for e in entries:
            ext = (e.get("ext") or "").lower()
            by_ext.setdefault(ext, e)
        ttml = next((by_ext[x] for x in ("xml", "ttml", "dfxp", "ebutt") if x in by_ext), None)
        vtt = by_ext.get("vtt")
        srt = by_ext.get("srt")
        ass = by_ext.get("ass")
        if not (ttml or vtt or srt or ass):
            continue
        names = " ".join(e.get("name") or "" for e in entries).strip()
        hay = " ".join(e.get("url", "") for e in entries) + " " + key + " " + names
        sdh = bool(re.search(r"(^|[_\W])(hoh|sdh|cc|sme|acc)([_\W]|$)|h[öo]rgesch[äa]digt|malentendant", hay, re.I))
        forced = bool(re.search(r"forced|erzwungen", key + " " + names, re.I)) and not sdh
        plan.append({"key": key, "lang": lang, "ttml": ttml, "vtt": vtt, "srt": srt,
                     "ass": ass, "sdh": sdh, "forced": forced, "names": names})
    rank = {l: i for i, l in enumerate(lang_order)}
    plan.sort(key=lambda p: (rank.get(p["lang"], len(rank)), p["sdh"] or p["forced"], p["key"]))
    return plan


# ---------------------------------------------------------------- TTML -> ASS
def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def lattrs(el):
    return {local(k): v for k, v in el.attrib.items()}


NAMED = {"white": "FFFFFF", "black": "000000", "red": "FF0000", "lime": "00FF00",
         "green": "008000", "blue": "0000FF", "yellow": "FFFF00", "cyan": "00FFFF",
         "aqua": "00FFFF", "magenta": "FF00FF", "fuchsia": "FF00FF", "gray": "808080",
         "grey": "808080", "silver": "C0C0C0"}


def css_rgb(c):
    """'#RRGGBB[AA]' / 'rgb(..)' / name -> 'RRGGBB' or None"""
    if not c:
        return None
    c = c.strip().lower()
    if c.startswith("#") and len(c) in (7, 9):
        return c[1:7].upper()
    m = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", c)
    if m:
        return "".join(f"{int(v):02X}" for v in m.groups())
    return NAMED.get(c)


def ass_color(rgb):
    return f"&H{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}&"


def hour_offset(starts, duration):
    """whole hours to subtract from subtitle times (broadcast time code like
    10:00:00 instead of 0): the offset under which most cues fall within the
    video; 0 if the cues already fit"""
    if not starts or not duration:
        return 0
    fits = lambda off: sum(1 for t in starts if -1 <= t - off <= duration + 60)
    best = max({0} | {int(t // 3600) * 3600 for t in starts}, key=lambda off: (fits(off), -off))
    return best if fits(best) > fits(0) else 0


def shift_events(events, duration):
    """subtitles with a broadcast time code are moved back by whole hours
    (players otherwise see an 11 hour file and cannot seek); cues that are
    still outside the video afterwards (strays before the programme start)
    are dropped"""
    off = hour_offset([ev[0] for ev in events], duration)
    if not off:
        return events
    out = [(max(b - off, 0), max(e - off, 0)) + tuple(rest) for b, e, *rest in events
           if -1 <= b - off <= duration]
    print(f"note: subtitle times moved back {off // 3600} h (broadcast time code)"
          + (f", {len(events) - len(out)} cue(s) outside the video dropped"
             if len(out) < len(events) else ""), file=sys.stderr)
    return out


def ttml_time(t, fps):
    t = t.strip()
    m = re.fullmatch(r"(\d+):(\d\d):(\d\d)(?:\.(\d+))?", t)
    if m:
        h, mi, s, frac = m.groups()
        return int(h) * 3600 + int(mi) * 60 + int(s) + (float("0." + frac) if frac else 0)
    m = re.fullmatch(r"(\d+):(\d\d):(\d\d):(\d+)(?:\.\d+)?", t)
    if m:
        h, mi, s, fr = m.groups()
        return int(h) * 3600 + int(mi) * 60 + int(s) + int(fr) / fps
    m = re.fullmatch(r"([\d.]+)(h|m|s|ms|f|t)", t)
    if m:
        v, u = float(m.group(1)), m.group(2)
        return {"h": v * 3600, "m": v * 60, "s": v, "ms": v / 1000, "f": v / fps,
                "t": v / 10_000_000}[u]
    raise ValueError(f"unsupported TTML time: {t}")


def ass_time(s):
    cs = int(round(s * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    sec, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"


def ttml_to_events(xml_bytes):
    """EBU-TT/TTML -> (events, fontsize); see write_ass() for the event format"""
    root = ET.fromstring(xml_bytes)
    ra = lattrs(root)
    fps = float(ra.get("frameRate", 30) or 30)
    rows = 15
    if "cellResolution" in ra:
        try:
            rows = int(ra["cellResolution"].split()[1])
        except (IndexError, ValueError):
            pass

    styles, regions = {}, {}
    for el in root.iter():
        n = local(el.tag)
        a = lattrs(el)
        ident = a.get("id")
        if n == "style" and ident:
            styles[ident] = a
        elif n == "region" and ident:
            regions[ident] = a

    def resolve(ids, seen=()):
        out = {}
        for sid in (ids or "").split():
            if sid in seen or sid not in styles:
                continue
            st = styles[sid]
            out.update(resolve(st.get("style"), seen + (sid,)))
            out.update({k: v for k, v in st.items() if k not in ("id", "style")})
        return out

    def eff(el, inherited):
        st = dict(inherited)
        st.update(resolve(el.get("style")))
        st.update({k: v for k, v in lattrs(el).items()
                   if k not in ("id", "style", "region", "begin", "end", "dur", "lang", "space")})
        return st

    # broadcast time code of the programme start (EBU-TT: often 10:00:00:00):
    # subtract it, the video starts at 0
    start = 0.0
    sop = next((e for e in root.iter() if local(e.tag) == "documentStartOfProgramme"), None)
    if sop is not None and (sop.text or "").strip():
        try:
            start = ttml_time(sop.text, fps)
        except ValueError:
            pass

    # font size from the default style (percent of a cell)
    fontsize = 54
    body = next((e for e in root.iter() if local(e.tag) == "body"), None)
    if body is None:
        raise ValueError("no TTML body")

    events = []

    def collect(p, st_in, begin_off):
        a = lattrs(p)
        st = eff(p, st_in)
        if "begin" not in a or not ("end" in a or "dur" in a):
            return
        b = ttml_time(a["begin"], fps) + begin_off
        e = ttml_time(a["end"], fps) + begin_off if "end" in a else b + ttml_time(a["dur"], fps)
        segs = []

        def walk(el, s):
            if el.text:
                segs.append((css_rgb(s.get("color")), el.text))
            for ch in el:
                if local(ch.tag) == "br":
                    segs.append(None)
                else:
                    walk(ch, eff(ch, s))
                if ch.tail:
                    segs.append((css_rgb(s.get("color")), ch.tail))
        walk(p, st)

        lines, cur = [], []
        for sg in segs + [None]:
            if sg is None:
                lines.append(cur)
                cur = []
            else:
                cur.append(sg)
        out_lines = []
        for ln in lines:
            ln = [(c, re.sub(r"\s+", " ", t)) for c, t in ln]
            while ln and not ln[0][1].strip():
                ln.pop(0)
            while ln and not ln[-1][1].strip():
                ln.pop()
            if not ln:
                continue
            ln[0] = (ln[0][0], ln[0][1].lstrip())
            ln[-1] = (ln[-1][0], ln[-1][1].rstrip())
            out_lines.append(ln)
        if not out_lines:
            return

        align = st.get("textAlign", "center")
        reg = regions.get(p.get("region") or st.get("region") or "", {})
        top = reg.get("displayAlign") == "before"
        an = {"left": 1, "start": 1, "center": 2, "right": 3, "end": 3}.get(align, 2) + (6 if top else 0)
        events.append((max(b - start, 0), max(e - start, 0), an,
                       [[(c, t, False) for c, t in ln] for ln in out_lines]))

    def descend(el, st, off):
        for ch in el:
            n = local(ch.tag)
            if n == "p":
                collect(ch, st, off)
            elif n in ("div", "body"):
                a = lattrs(ch)
                o = off + (ttml_time(a["begin"], fps) if "begin" in a else 0)
                descend(ch, eff(ch, st), o)

    bst = eff(body, {})
    for d in body.iter():
        if local(d.tag) == "div":
            fs = eff(d, bst).get("fontSize", "")
            m = re.fullmatch(r"([\d.]+)%", fs.strip()) if fs else None
            if m:
                fontsize = max(30, min(80, round(1080 / rows * float(m.group(1)) / 100)))
            break
    descend(body, bst, 0.0)
    events.sort(key=lambda x: x[0])
    return events, fontsize


# ---------------------------------------------------------------- WebVTT / SRT
VTT_TS = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def vtt_time(t):
    m = VTT_TS.fullmatch(t.strip())
    if not m:
        raise ValueError(t)
    h, mi, sec, frac = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(sec) + int(frac.ljust(3, "0")) / 1000


def vtt_to_events(text):
    """WebVTT (incl. STYLE ::cue(.class){color:..}, <c.class>, <i>) or SRT -> events"""
    import html
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    classes, events = {}, []
    for blk in re.split(r"\n[ \t]*\n", text):
        lines = blk.strip("\n").split("\n")
        first = lines[0].strip() if lines else ""
        if not first or first.startswith(("WEBVTT", "NOTE", "REGION")):
            continue
        if first.startswith("STYLE"):
            for sel, body in re.findall(r"::cue\(([^)]*)\)\s*\{([^}]*)\}", "\n".join(lines[1:])):
                m = re.search(r"(?<![-\w])color\s*:\s*([^;]+)", body)
                rgb = css_rgb(m.group(1)) if m else None
                if rgb:
                    for cls in re.findall(r"\.([\w-]+)", sel):
                        classes[cls] = rgb
            continue
        ti = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if ti is None:
            continue
        m = re.match(r"\s*(\S+)\s+-->\s+(\S+)(.*)", lines[ti])
        try:
            b, e = vtt_time(m.group(1)), vtt_time(m.group(2))
        except (ValueError, AttributeError):
            continue
        settings = dict(re.findall(r"([\w-]+):(\S+)", m.group(3)))
        out = []
        col, it, stack = None, False, []
        for raw in lines[ti + 1:]:
            segs = []
            for tok in re.split(r"(<[^>]*>)", raw):
                if not tok:
                    continue
                if tok.startswith("<"):
                    inner = tok[1:-1].strip()
                    if inner.startswith("/"):
                        if stack:
                            col, it = stack.pop()
                        continue
                    tm = re.match(r"([a-zA-Z]+)((?:\.[\w-]+)*)", inner)
                    if not tm:          # <00:00:01.000> karaoke timestamps etc.
                        continue
                    stack.append((col, it))
                    if tm.group(1).lower() == "i":
                        it = True
                    for cls in tm.group(2).split(".")[1:]:
                        rgb = classes.get(cls) or (None if cls.startswith("bg") else css_rgb(cls))
                        if rgb:
                            col = rgb
                    if tm.group(1).lower() == "font":
                        fm = re.search(r'color\s*=\s*"?([^" >]+)', inner)
                        if fm and css_rgb(fm.group(1)):
                            col = css_rgb(fm.group(1))
                    continue
                segs.append((col, html.unescape(tok), it))
            segs = [(c, re.sub(r"\s+", " ", t), i) for c, t, i in segs]
            while segs and not segs[0][1].strip():
                segs.pop(0)
            while segs and not segs[-1][1].strip():
                segs.pop()
            if segs:
                segs[0] = (segs[0][0], segs[0][1].lstrip(), segs[0][2])
                segs[-1] = (segs[-1][0], segs[-1][1].rstrip(), segs[-1][2])
                out.append(segs)
        if not out:
            continue
        an = {"start": 1, "left": 1, "end": 3, "right": 3}.get(settings.get("align", ""), 2)
        line = settings.get("line", "").split(",")[0]
        if (line.endswith("%") and float(line[:-1] or 100) < 50) or re.fullmatch(r"\d+", line or "x"):
            an += 6
        ev = (b, e, an, out)
        if not events or events[-1] != ev:      # merged HLS segments may repeat cues
            events.append(ev)
    events.sort(key=lambda x: x[0])
    return events


# ---------------------------------------------------------------- writers
# event: (begin_s, end_s, ass_alignment, lines); line: [(rgb or None, text, italic), ...]
def write_ass(events, title="Subtitles", fontsize=54):
    hdr = (
        "[Script Info]\n"
        f"Title: {title}\n"
        "ScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,Verdana,{fontsize},&H00FFFFFF,&H00FFFFFF,&H3D000000,&H3D000000,"
        "0,0,0,0,100,100,0,0,3,4,0,2,192,192,108,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    out = []
    for b, e, an, lines in events:
        text, cur, curit = [] if an == 2 else ["{\\an%d}" % an], None, False
        for i, ln in enumerate(lines):
            if i:
                text.append(r"\N")
            for col, t, it in ln:
                col, tags = col or "FFFFFF", ""
                if col != cur:
                    if not (cur is None and col == "FFFFFF"):
                        tags += "\\c" + ass_color(col)
                    cur = col
                if it != curit:
                    tags += "\\i1" if it else "\\i0"
                    curit = it
                if tags:
                    text.append("{" + tags + "}")
                text.append(t.replace("\\", "\u29F5").replace("{", "(").replace("}", ")"))
        out.append(f"Dialogue: 0,{ass_time(b)},{ass_time(e)},Default,,0,0,0,,{''.join(text)}")
    return hdr + "\n".join(out) + "\n"


def write_srt(events):
    def ts(x):
        ms = int(round(x * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    out = []
    for n, (b, e, an, lines) in enumerate(events, 1):
        txt = "\n".join("".join(f"<i>{t}</i>" if it else t for c, t, it in ln) for ln in lines)
        out.append(f"{n}\n{ts(b)} --> {ts(e)}\n{txt}\n")
    return "\n".join(out)


def media_duration(path, stream=None):
    """duration in seconds (ffprobe), of one stream ("v:0") if given; None"""
    cmd = ["ffprobe", "-v", "error"]
    if stream:
        cmd += ["-select_streams", stream, "-show_entries", "stream=duration:stream_tags=DURATION"]
    else:
        cmd += ["-show_entries", "format=duration"]
    r = subprocess.run(cmd + ["-of", "json", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout or "{}")
        if stream:
            st = (j.get("streams") or [{}])[0]
            d = st.get("duration") or (st.get("tags") or {}).get("DURATION")
            if d and ":" in str(d):
                h, m, sec = str(d).split(":")
                return int(h) * 3600 + int(m) * 60 + float(sec)
            return float(d) if d else None
        return float(j["format"]["duration"])
    except (ValueError, KeyError, IndexError):
        return None


def ttml_to_ass(xml_bytes, title="Subtitles"):
    events, fontsize = ttml_to_events(xml_bytes)
    return write_ass(events, title, fontsize)


# ---------------------------------------------------------------- helpers
def run(cmd, **kw):
    if cmd and cmd[0] == "yt-dlp":
        cmd = ytdlp_cmd(cmd)
    print("+ " + " ".join(cmd if len(cmd) < 40 else cmd[:40] + ["..."]), file=sys.stderr)
    subprocess.run(cmd, check=True, **kw)


def ffmpeg_convert(src, dst):
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), str(dst)])
    return dst


def safe_name(s):
    s = s.replace("/", "-").replace(":", " -")
    s = re.sub(r"[^\w .,()'&+\-]+", "_", s, flags=re.UNICODE).strip(" ._")
    return re.sub(r"\s+", " ", s) or "video"


YEAR_DESC_RE = re.compile(
    r"^\s*(?:Spielfilm|Fernsehfilm|Kinofilm|TV-Film|Film|Dokumentarfilm|Animationsfilm|Kurzfilm|"
    r"Komödie|Thriller|Drama|Krimi|Western|Tragikomödie|Liebesfilm|Actionfilm|Horrorfilm)"
    r"\b[^\n.]{0,60}?\b((?:19|20)\d\d)\b", re.I)


def production_year(info, url, st=None):
    """year the film was made: from the description ("Spielfilm USA 2024",
    "Fernsehfilm Deutschland 2005"), else for ZDF movies the movie page's
    productionPeriod (https://www.zdf.de/filme/<slug>-movie-NNN); kept in
    the state's "meta" as "production_year" ("" = none found)"""
    return production_year_src(info, url, st)[0]


def production_year_src(info, url, st=None, fetch=True):
    """(year or None, where from: "description", "ZDF movie page", "none");
    fetch=False: no page fetch (and nothing stored if it would be needed)"""
    e = st.ep(url) if st else None
    meta = (e or {}).get("meta")
    if meta is not None and "production_year" in meta:
        return meta["production_year"] or None, meta.get("production_year_from") or "stored"
    if info.get("production_year"):
        return info["production_year"], info.get("production_year_from") or "stored"
    year, src = None, "none"
    m = YEAR_DESC_RE.search(info.get("description") or "")
    if m:
        year, src = m.group(1), "description"
    page = info.get("webpage_url") or url or ""
    mm = re.search(r"zdf\.de/(?:play|video)/filme/([a-z0-9-]+-movie-\d+)", page)
    if not year and mm and not fetch:
        return None, "not fetched"
    if not year and mm:
        try:
            h = re.sub(r'\\+"', '"', http_get(f"{ZDF}/filme/{mm.group(1)}"))
            y = re.search(r'"productionPeriod"\s*:\s*\{\s*"label"\s*:\s*"\D*((?:19|20)\d\d)', h)
            if y:
                year, src = y.group(1), "ZDF movie page"
        except Exception as ex:
            print(f"warning: no production year for {with_name(url, st)}: {ex}", file=sys.stderr)
            return None, "lookup failed"    # not stored: tried again next time
    if meta is not None:
        meta["production_year"] = year or ""
        meta["production_year_from"] = src
        st.dirty = True
    return year, src


YEAR_DEBUGGED = set()


def zdf_pseudo_numbers(page):
    """ZDF gives movies (/filme/...) and the videos of its collections of ARD
    or ARTE content (/serien/collection-index-page-...) a season = year and
    a running number (An Unfinished Film: season 2026, episode 237); those
    are not episode numbers"""
    return bool(re.search(r"zdf\.de/(?:play|video)/(?:filme/|serien/collection-index-page-)", page))


def episode_info(info, url):
    """(series, season, episode); numbers from yt-dlp, else from the ZDF page,
    the ARD URL slug (...-s01-e02) or the ARTE title ("X - Staffel 2 (1/6)")"""
    series = info.get("series")
    season, episode = info.get("season_number"), info.get("episode_number")
    page = info.get("webpage_url") or url or ""
    if zdf_pseudo_numbers(page):
        return series, None, None
    if (season is None or episode is None) and "zdf.de/" in page and "/serien/" in page:
        try:
            n = zdf_episode_numbers(http_get(page), page.rstrip("/").rsplit("/", 1)[-1])
            if n:
                season, episode = n
        except Exception as e:
            print(f"warning: no episode info from {page}: {e}", file=sys.stderr)
    if (season is None or episode is None) and "arte.tv/" in page:
        m = ARTE_TITLE_RE.match(info.get("title") or "")
        if not m:
            # episodes with their own name: yt-dlp's title is only that name,
            # "Series - Staffel N (k/M)" is in ARTE's player config
            pm, lm = ARTE_PID_RE.search(page), re.search(r"arte\.tv/(\w\w)/", page)
            if pm:
                try:
                    meta = json.loads(http_get(ARTE_CONFIG.format(
                        lang=lm.group(1) if lm else "de", pid=pm.group(1))))["data"]["attributes"]["metadata"]
                    m = ARTE_TITLE_RE.match(meta.get("title") or "")
                except Exception as e:
                    print(f"warning: no ARTE metadata for {page}: {e}", file=sys.stderr)
        if m:
            season, episode = int(m.group(2) or 1), int(m.group(3))
            series = series or m.group(1).strip()
    if (season is None or episode is None) and "ardmediathek.de/" in page:
        m = ARD_VIDEO_RE.search(page)
        em = ARD_EP_RE.search(m.group(2)) if m else None
        if em:
            season, episode = int(em.group(1)), int(em.group(2))
    if season is None or episode is None:
        return series, None, None
    if not series:
        m = re.search(r"/serien/([a-z0-9-]+?)(?:-\d+)?/", page) or \
            re.search(r"ardmediathek\.de/video/([a-z0-9-]+)/", page)
        if m:
            series = " ".join(w.capitalize() for w in m.group(1).split("-"))
    return series, int(season), int(episode)


def episode_title(title, series):
    """Episode title without what the filename already says: the series name,
    "Folge N", "Staffel N", "Episode N", "Season N", "S01E02", "(3/8)".
    ARD titles like "Folge 1 · Staffel 2 | Babylon Berlin" become ""."""
    t = title or ""
    t = re.sub(r"\b(Folge|Episode|Staffel|Season)\s*\d+\b", " | ", t, flags=re.I)
    t = re.sub(r"\bS\d{1,3}\s*/?\s*E\d{1,4}\b", " | ", t, flags=re.I)
    t = re.sub(r"\(\s*\d+\s*/\s*\d+\s*\)", " | ", t)
    t = re.sub(r"[(\[][\s·•|:,;/\-–—]*[)\]]", " | ", t)     # brackets emptied above
    if series:      # only as a separate part, "Das Geheimnis von Twin Peaks" stays
        sp = r"\s*[-|·•:–—]\s*"
        t = re.sub(r"(^|" + sp + r")" + re.escape(series) + r"(?=" + sp + r"|\s*$)", " | ", t.strip(), flags=re.I)
    sep = r"[\s·•|:,;/\-–—]+"
    parts = [re.sub("^" + sep + "|" + sep + "$", "", x) for x in re.split(r"\s*[·•|]\s*", t)]
    parts = [x for x in parts if re.search(r"\w", x)]
    return " - ".join(parts)


def file_name(title):
    """'James Bond 007 - Casino Royale' -> 'James_Bond_007.Casino_Royale';
    separators " | ", " · ", " • ", " – ", " — " count like " - " """
    t = re.sub(r"\s*[|·•]\s*|\s+[–—]\s+", " - ", title or "")
    s = safe_name(t).replace(" - ", ".")
    return re.sub(r"\.{2,}", ".", s.replace(" ", "_")).strip("._") or "video"


def file_name_v3(title):
    """file_name() of versions 1-4 (for renaming old files)"""
    s = safe_name(title).replace(" - ", ".")
    return re.sub(r"\.{2,}", ".", s.replace(" ", "_"))


def describe(f):
    return " ".join(str(x) for x in (f.get("format_id"), f.get("resolution"),
                                     f.get("fps") and f"{f['fps']:g}fps", f.get("vcodec"),
                                     f.get("tbr") and f"{f['tbr']:.0f}k") if x)


# ---------------------------------------------------------------- ZDF index pages
ZDF = "https://www.zdf.de"
# /filme/<slug>-movie-NNN, relative or absolute, possibly inside escaped JSON
MOVIE_RE = re.compile(r'(?:https://www\.zdf\.de)?(/filme/[a-z0-9-]+-movie-\d+)(?![a-z0-9/-])')
# "heroVideo":{"canonical":"<video-slug>"  (quotes may be backslash-escaped)
CANON_RE = re.compile(r'heroVideo\\*"\s*:\s*\{\\*"canonical\\*"\s*:\s*\\*"([a-z0-9-]+)')
# direct video links: /video/<section>/<parent>/<video> or /play/...
DIRECT_RE = re.compile(r'(?:https://www\.zdf\.de)?/(?:video|play)/([a-z]+/[a-z0-9-]+/[a-z0-9-]+)(?![a-z0-9/-])')
# fallback: tracking target_url .../video/filme/<movie>/<video>
TARGET_RE = re.compile(r'zdf\.de/(?:video|play)(/filme/[a-z0-9-]+-movie-\d+)/([a-z0-9-]+)')


HTTP_LOCK = threading.Lock()
HTTP_PAUSE_UNTIL = {}           # host -> time.time() until which to wait (429)
PARALLEL = 1                    # fetches one after the other (ZDF blocks bursts)
HOST_GAP = {"zdf.de": 1.0}      # seconds between two requests to such a host
YTDLP_SLEEP = 1.0               # yt-dlp --sleep-requests for HOST_GAP hosts
HOST_LAST = {}                  # host suffix -> time of the last request
DEBUG = False                   # --debug: log every server request


def throttle(url, how):
    """wait so requests to a HOST_GAP host are that far apart; --debug: log
    the request ("debug HH:MM:SS.mmm <how>: <url>")"""
    import time
    host = urllib.parse.urlsplit(url).netloc.lower()
    key = next((k for k in HOST_GAP if host == k or host.endswith("." + k)), None)
    if key:
        with HTTP_LOCK:
            now = time.time()
            start = max(now, HOST_LAST.get(key, 0) + HOST_GAP[key])
            HOST_LAST[key] = start
        if start > now:
            time.sleep(start - now)
    if DEBUG:
        import datetime
        print(f"debug {datetime.datetime.now():%Y-%m-%d %H:%M:%S.%f}"[:-3] + f" {how}: {url}",
              file=sys.stderr, flush=True)


def ytdlp_cmd(cmd):
    """yt-dlp command line with throttling/logging for its URL; for HOST_GAP
    hosts yt-dlp also sleeps between its own requests (--sleep-requests)"""
    url = next((c for c in reversed(cmd) if isinstance(c, str) and re.match(r"https?://", c)), None)
    if not url:
        jf = next((cmd[i + 1] for i, c in enumerate(cmd[:-1]) if c == "--load-info-json"), None)
        try:
            url = json.loads(Path(jf).read_text(encoding="utf-8")).get("webpage_url") if jf else None
        except (OSError, ValueError):
            url = None
    if url:
        throttle(url, "yt-dlp")
        host = urllib.parse.urlsplit(url).netloc.lower()
        slow = any(host == k or host.endswith("." + k) for k in HOST_GAP)
        if slow and YTDLP_SLEEP and "--sleep-requests" not in cmd:
            cmd = [cmd[0], "--sleep-requests", str(YTDLP_SLEEP)] + list(cmd[1:])
    return cmd


def ytdlp_run(cmd, **kw):
    return subprocess.run(ytdlp_cmd(cmd), **kw)


def http_get(url, tries=6):
    """page text; on HTTP 429/503 (rate limit) wait (Retry-After, else 5, 10,
    20 ... s, at most 120 s) and try again; all threads pause for that host"""
    import time
    import urllib.error
    host = urllib.parse.urlsplit(url).netloc
    for i in range(tries):
        with HTTP_LOCK:
            wait = HTTP_PAUSE_UNTIL.get(host, 0) - time.time()
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        throttle(url, "http")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or i == tries - 1:
                raise
            ra = e.headers.get("Retry-After") if e.headers else None
            delay = min(120, int(ra) if ra and ra.isdigit() else 5 * 2 ** i)
            with HTTP_LOCK:
                until = time.time() + delay
                if until > HTTP_PAUSE_UNTIL.get(host, 0):
                    HTTP_PAUSE_UNTIL[host] = until
                    print(f"note: {host}: HTTP {e.code}, waiting {delay} s", file=sys.stderr)


def zdf_play_url(movie_path):
    try:
        html = http_get(ZDF + movie_path)
    except Exception as e:
        print(f"warning: {movie_path}: {e}", file=sys.stderr)
        return None
    m = CANON_RE.search(html)
    if m:
        return f"{ZDF}/play{movie_path}/{m.group(1)}"
    for mp, vid in TARGET_RE.findall(html):
        if mp == movie_path:
            return f"{ZDF}/play{movie_path}/{vid}"
    print(f"warning: {movie_path}: no video id found", file=sys.stderr)
    return None


EPINFO_RE = re.compile(r'"episodeInfo":\{([^}]*)\}')
SEASONS_RE = re.compile(r'"number":(\d+),"title":"[^"]*","countEpisodes"')


def zdf_episode_numbers(html, slug):
    """(season, episode) of video <slug> from its ZDF page, or None"""
    html = html.replace('\\"', '"')
    pos = html.find('"canonical":"%s"' % slug)
    m = EPINFO_RE.search(html, pos, pos + 20000) if pos >= 0 else None
    if m:
        info = m.group(1)
    else:
        infos = list(dict.fromkeys(EPINFO_RE.findall(html)))
        info = infos[0] if len(infos) == 1 else ""
    sm = re.search(r'"seasonNumber":(\d+)', info)
    em = re.search(r'"episodeNumber":(\d+)', info)
    return (int(sm.group(1)), int(em.group(1))) if sm and em else None


ZDF_SITEMAP = ZDF + "/mediathek-sitemap.xml"
ZDF_MOVIE_CACHE = {}    # /filme/<slug>-movie-NNN -> play URL; the state's "zdf_movies"


def zdf_sitemap_movies(trailers=False):
    """https://www.zdf.de/filme: that page builds its rows in the browser
    (api.zdf.de), so the movies are taken from ZDF's Mediathek sitemap
    instead: every /filme/<slug>-movie-NNN page, resolved to its play URL
    (/video/filme/... entries of the sitemap belong to film series and are
    left out)"""
    from concurrent.futures import ThreadPoolExecutor
    parts = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", http_get(ZDF_SITEMAP))
    with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
        xmls = list(ex.map(lambda u: http_get(u) if u.endswith(".xml") else "", parts))
    movies = []
    for x in xmls:
        movies += re.findall(r"<loc>\s*https://www\.zdf\.de(/filme/[a-z0-9-]+-movie-\d+)\s*</loc>", x)
    movies = list(dict.fromkeys(movies))
    n_trailers = 0
    if not trailers:
        keep = [m for m in movies if not re.search(r"/trailer(?:-|$)", m)]
        n_trailers, movies = len(movies) - len(keep), keep
    known = sum(1 for mv in movies if ZDF_MOVIE_CACHE.get(mv))
    if len(movies) > known:
        print(f"zdf: Filme (sitemap): {len(movies)} movie pages, {known} known, "
              f"fetching {len(movies) - known}", file=sys.stderr)
    urls = []
    for mv in movies:
        u = ZDF_MOVIE_CACHE.get(mv) or zdf_play_url(mv)
        if u:
            ZDF_MOVIE_CACHE[mv] = u
            urls.append(u)
    for mv in [mv for mv in ZDF_MOVIE_CACHE if mv not in set(movies)]:
        del ZDF_MOVIE_CACHE[mv]         # gone from the sitemap
    print(f"zdf: Filme (sitemap): {len(urls)} videos listed; numbered: 0 seasons, 0 episodes; "
          f"{len(urls)} without number; skipped {n_trailers} trailers (--trailers), "
          f"{len(movies) - len(urls)} without video", file=sys.stderr)
    return urls


def zdf_play_urls(index_url, trailers=False, extras=False):
    """Play URLs of all videos on a ZDF index page (collection, series, ...).
    Direct /video/ or /play/ links are used as they are; /filme/...-movie-NNN
    pages without such a link are resolved by fetching the movie page.
    Series pages: all seasons are fetched (?staffel=N), only numbered episodes
    are kept (extras need --extras) and the result is sorted by season/episode."""
    from concurrent.futures import ThreadPoolExecutor
    base = index_url.split("?")[0].split("#")[0]
    if re.fullmatch(r"https?://(?:www\.)?zdf\.de/filme/?", base):
        return zdf_sitemap_movies(trailers)
    is_series = "/serien/" in base
    html = http_get(index_url)
    title = meta_tag(html, "og:title") or base.rstrip("/").rsplit("/", 1)[-1]
    title = re.split(r"\s+[-|]\s+(?:Staffel\s+\d+|.*jetzt streamen|ZDF\w*)", title)[0].strip()
    pages = [html]
    n_trailers, n_extras, numbered, keep = 0, 0, [], []
    with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
        if is_series:
            seasons = list(dict.fromkeys(SEASONS_RE.findall(html.replace('\\"', '"'))))
            if len(seasons) > 1:
                pages += list(ex.map(lambda n: http_get(f"{base}?staffel={n}"), seasons))
        urls, parents, trailer_keys = [], set(), set()
        for page in pages:
            for path in dict.fromkeys(DIRECT_RE.findall(page)):
                section, parent, slug = path.split("/")
                if not trailers and re.match(r"trailer(?:-|$)", slug):
                    trailer_keys.add(slug)
                    continue
                u = f"{ZDF}/play/{path}"
                if u not in urls:
                    urls.append(u)
                    parents.add(f"/{section}/{parent}")
        n_trailers = len(trailer_keys)
        movies = [m for m in dict.fromkeys(MOVIE_RE.findall(html)) if m not in parents]
        urls += [u for u in ex.map(zdf_play_url, movies) if u and u not in urls]

        if is_series and urls:
            def numbers(u):
                try:
                    return zdf_episode_numbers(http_get(u), u.rstrip("/").rsplit("/", 1)[-1])
                except Exception:
                    return None
            nums = list(ex.map(numbers, urls))
            numbered = sorted((n, u) for n, u in zip(nums, urls) if n)
            if numbered:            # a series with episode numbers
                rest = [u for n, u in zip(nums, urls) if not n]
                keep = [u for u in rest if extras or (trailers and re.search(r"/trailer(?:-|/|$)", u))]
                for u in rest:
                    if u not in keep:
                        n_extras += 1
                        print(f"skipped (no episode number, use --extras): {u}", file=sys.stderr)
                urls = [u for n, u in numbered] + keep
    n_seasons = len({n[0] for n, u in numbered})
    print(f"zdf: {title}: {len(urls)} videos listed; "
          f"numbered: {n_seasons} seasons, {len(numbered)} episodes; "
          f"{len(urls) - len(numbered)} without number; skipped "
          f"{n_trailers} trailers (--trailers), {n_extras} extras (--extras)", file=sys.stderr)
    if not urls:
        print(f"warning: no video links found in {index_url}", file=sys.stderr)
    return urls


# ---------------------------------------------------------------- ARD index pages
ARD = "https://www.ardmediathek.de"
ARD_SEASON_RE = re.compile(r'/serie/([a-z0-9-]+)/staffel-(\d+)/([A-Za-z0-9_=-]+)/(\d+)')
ARD_VIDEO_RE = re.compile(r'/video/([a-z0-9-]+)/([a-z0-9-]+)/([a-z0-9-]+)/([A-Za-z0-9_=-]+)(?![A-Za-z0-9_=/-])')
ARD_EP_RE = re.compile(r'-s(\d+)-e(\d+)(?:-([a-z-]+))?$')
def separate_part_re(words):
    """regex for words only as a separate part of a title: in brackets, or
    split off by - | : · – — at its start or end. "Folge 3 (Audiodeskription)",
    "X - Trailer", "Trailer: X" match; "Klare Sprache beim Mord" does not."""
    return re.compile(r'[(\[]\s*(?:' + words + r')\s*[)\]]|'
                      r'(?:^|\s[-–—]|[|:·•])\s*(?:' + words + r')\s*$|'
                      r'^\s*(?:' + words + r')\s*(?:[|:·•]|\s[-–—]\s)', re.I)


# variant slugs (older ARD page method): only at the end of the slug
ARD_VARIANT_RE = re.compile(r'-(?:audiodeskription|mit-gebaerdensprache|gebaerdensprache|originalversion|'
                            r'omu|(?:klarer?|leichter?|einfacher?)-sprache|hoerfassung)(?:-s\d+-e\d+)?$')


def video_key(url):
    """ID used to compare/deduplicate play URLs: ARTE programme ID, else
    the last path component"""
    m = ARTE_PID_RE.search(url)
    if m:
        return m.group(1)
    return url.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]


def ard_ytdlp_entries(index_url):
    """flat playlist entries yt-dlp finds for an ARD series/season URL"""
    try:
        r = ytdlp_run(["yt-dlp", "--encoding", "utf-8", "--flat-playlist", "-J",
                            "--no-warnings", index_url], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
        if r.returncode:
            raise YtdlpError(ytdlp_error(r.stderr) or f"exit status {r.returncode}")
        out, todo = [], [json.loads(r.stdout)]
        while todo:
            e = todo.pop(0)
            if e.get("entries"):
                todo[0:0] = [x for x in e["entries"] if x]
            elif e.get("url") or e.get("webpage_url"):
                out.append(e)
        return out
    except Exception as e:
        print(f"warning: yt-dlp listing failed for {index_url}: {e}", file=sys.stderr)
        return []


ARD_API = "https://api.ardmediathek.de/page-gateway"
ARD_GROUPING_RE = re.compile(r'/(?:serie|sendung|film)/([a-z0-9-]+)/(?:staffel-\d+/)?(Y3Jp[A-Za-z0-9_=-]+)')
ARD_SXEY_RE = re.compile(r'\(S(\d+)/E(\d+)\)')
# AD, sign language, OV, Hörfassung, klare Sprache ... only as a separate part
# of the title ("Klare Sprache beim Mord" would be an episode title)
ARD_VARIANT_TITLE_RE = separate_part_re(
    r'(?:mit\s+)?Audiodeskription|(?:mit\s+)?Gebärdensprache|Originalversion|OmU|Hörfassung|'
    r'(?:in\s+)?(?:klarer?|leichter?|einfacher?)[\s_-]+Sprache|mit\s+\w+\s+Untertiteln?')
# ARD season widgets ("Staffel 10 mit Audiodeskription") are no episode titles
ARD_VARIANT_WIDGET_RE = re.compile(r'Audiodeskription|Gebärdensprache|Originalversion|\bOmU\b|Hörfassung|'
                                   r'\b(?:klarer?|leichter?|einfacher?)\s+Sprache\b', re.I)


def ard_slug(s):
    """URL slug as the ARD Mediathek builds it from a title"""
    import unicodedata
    s = s.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ard_widget_teasers(w):
    """all teasers of a page-gateway widget, fetching further pages"""
    import urllib.parse
    ts = list(w.get("teasers") or [])
    total = (w.get("pagination") or {}).get("totalElements") or 0
    href = ((w.get("links") or {}).get("self") or {}).get("href")
    if len(ts) >= total or not href:
        return ts
    if href.startswith("/"):
        href = "https://api.ardmediathek.de" + href
    base, _, q = href.partition("?")
    params = dict(urllib.parse.parse_qsl(q))
    ts, page = [], 0
    while len(ts) < total:
        params.update(pageNumber=str(page), pageSize="200")
        new = json.loads(http_get(base + "?" + urllib.parse.urlencode(params))).get("teasers") or []
        if not new:
            break
        ts += new
        page += 1
    return ts


ARD_OV_RE = re.compile(r"\s*-?\s*\(?\b(?:Originalversion|OV)\b\)?\s*$", re.I)
_ard_groupings = {}


def ard_grouping(gid):
    """(grouping page JSON, [(widget, all its teasers)]) of an ARD series,
    widgets itemsOfSeason first; cached per run"""
    if gid not in _ard_groupings:
        from concurrent.futures import ThreadPoolExecutor
        j = json.loads(http_get(f"{ARD_API}/pages/ard/grouping/{gid}?seasoned=true&embedded=true"))
        widgets = [w for w in j.get("widgets") or []
                   if w.get("compilationType") in ("itemsOfSeason", "itemsOfShow")]
        widgets.sort(key=lambda w: w.get("compilationType") != "itemsOfSeason")
        with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
            lists = list(ex.map(ard_widget_teasers, widgets))
        _ard_groupings[gid] = (j, list(zip(widgets, lists)))
    return _ard_groupings[gid]


ARD_COLLECTION_RE = re.compile(r'/sammlung/([a-z0-9-]+)/([A-Za-z0-9_-]+)')


def ard_collection(cid, kind="editorial", seen=None):
    """(editorial page JSON, [(widget, all its teasers)]) of an ARD collection
    (/sammlung/<slug>/<id>); its widgets are paged (100 per page). Teasers
    linking to another collection (type "compilation", e.g. "Blohm und Eden
    | München" inside "Polizeiruf 110-Folgen mit Eyckhoff") are replaced by
    that collection's widgets."""
    seen = set() if seen is None else seen
    seen.add(cid)
    j = json.loads(http_get(f"{ARD_API}/pages/ard/{kind}/{cid}?embedded=true"))
    widgets = [w for w in j.get("widgets") or [] if w.get("teasers") is not None]
    out = []
    for w in widgets:
        ts, subs = [], []
        for t in ard_widget_teasers(w):
            target = (t.get("links") or {}).get("target") or {}
            m = re.search(r"/pages/ard/(compilation|editorial)/([^/?#]+)", target.get("href") or "")
            if t.get("type") == "compilation" or m:
                sid = m.group(2) if m else target.get("urlId") or target.get("id")
                skind = m.group(1) if m else "compilation"
                if sid and sid not in seen:
                    try:
                        sj, swl = ard_collection(sid, skind, seen)
                        print(f"ard: + sub-collection {sj.get('title') or sid} "
                              f"[{sum(len(x) for _, x in swl)}]", file=sys.stderr)
                        subs += swl
                    except Exception as e:
                        print(f"warning: ARD sub-collection {sid}: {e}", file=sys.stderr)
                continue
            ts.append(t)
        out += [(w, ts)] + subs
    return j, out


def ard_is_ov(widget_title, title):
    """ARD original version ("Staffel 1 Originalversion", "... - (Originalversion)")"""
    return bool(re.search(r"\bOriginalversion\b", widget_title or "", re.I) or ARD_OV_RE.search(title or ""))


def ard_ov_key(title):
    """compare key of an episode title without the OV marker"""
    return ard_slug(ARD_OV_RE.sub("", title or ""))


def ard_ov_url(url, duration=None):
    """URL of the ARD original version ("Originalversion") of an episode
    URL, or None: same series (item API show.id), same title without the
    OV marker, else the same (Sxx/Eyy) if that is unique"""
    vid = video_key(url)
    w = (json.loads(http_get(f"{ARD_API}/pages/ard/item/{vid}?embedded=true")).get("widgets") or [{}])[0]
    title, gid = w.get("title") or "", (w.get("show") or {}).get("id")
    if not gid or ard_is_ov("", title):
        return None
    _, wl = ard_grouping(gid)
    ovs = [t for w2, ts in wl for t in ts if ard_is_ov(w2.get("title"), t.get("longTitle"))
           and not ARD_VARIANT_TITLE_RE.search(ARD_OV_RE.sub("", t.get("longTitle") or ""))]
    if not ovs:
        return None
    hit = [t for t in ovs if ard_ov_key(t.get("longTitle")) == ard_ov_key(title)]
    m = ARD_SXEY_RE.search(title)
    if not hit and m:
        same = [t for t in ovs if (om := ARD_SXEY_RE.search(t.get("longTitle") or ""))
                and om.groups() == m.groups()]
        hit = same if len(same) == 1 else []
    return f"{ARD}/video/{hit[0]['id']}" if hit else None


def ard_api_play_urls(index_url, trailers=False, extras=False, variants=False):
    """Episodes of an ARD series via the page-gateway API: the grouping page
    with seasoned=true has one widget per season (and per audio description
    season) plus one with all items of the show (extras, trailers, episodes
    not in any season). Short show URLs (ardmediathek.de/inallerfreundschaft)
    are resolved via the first series link on the page ("Zu den Staffeln").
    None if the URL can't be resolved."""
    cm = ARD_COLLECTION_RE.search(index_url)
    if cm:                  # collection ("Sammlung"), e.g. all Tatort episodes
        show, collection = None, cm.group(1)
        j, wl = ard_collection(cm.group(2))
    else:
        collection = None
        m = ARD_GROUPING_RE.search(index_url)
        if not m:
            m = ARD_GROUPING_RE.search(http_get(index_url))
            if not m:
                return None
            print(f"ard: series {ARD}{m.group(0)}", file=sys.stderr)
        show, gid = m.groups()
        j, wl = ard_grouping(gid)
    widgets, lists = [w for w, _ in wl], [ts for _, ts in wl]

    episodes, specials, seen = [], [], set()
    skipped = {"variant": 0, "trailer": 0, "extra": 0, "duplicate": 0, "ov": 0, "short": 0}
    n_seasons, dup = 0, set()
    for w, ts in zip(widgets, lists):
        wvariant = bool(ARD_VARIANT_WIDGET_RE.search(w.get("title") or ""))
        if w.get("compilationType") == "itemsOfSeason" and not wvariant:
            n_seasons += 1
        for t in ts:
            target = (t.get("links") or {}).get("target") or {}
            # collections number their teasers ("<collection>:<n>"): the
            # video's own id is the link target's
            tid = target.get("urlId") or target.get("id") or t.get("id")
            if not tid or tid in seen:
                continue
            seen.add(tid)
            title = t.get("longTitle") or t.get("mediumTitle") or t.get("shortTitle") or ""
            kind = t.get("coreAssetType") or ""
            if ard_is_ov(w.get("title"), title) and not variants:
                skipped["ov"] += 1          # its audio is added by download (--no-ov)
                continue
            if collection:
                # ARD types real episodes in collections as bonus content too
                # ("Dinge, die noch zu tun sind"): only titles count there
                kind = "EXTRA_TRAILER" if TRAILER_TITLE_RE.search(title) else "EPISODE"
            if EXTRA_TITLE_RE.search(title) and kind == "EPISODE":
                kind = "EXTRA_BONUS_CONTENT"
            if kind == "EXTRA_TRAILER" or (kind.startswith("EXTRA") and title.startswith("Trailer")):
                if not trailers:
                    skipped["trailer"] += 1
                    continue
            elif kind.startswith("EXTRA"):
                if not extras:
                    skipped["extra"] += 1
                    continue
            if (wvariant or ARD_VARIANT_TITLE_RE.search(title)) and not variants:
                skipped["variant"] += 1
                continue
            chan = (target.get("partner") or "ard").lower()
            vshow = show or ard_slug((t.get("show") or {}).get("title") or "") or collection
            u = f"{ARD}/video/{vshow}/{ard_slug(title) or 'video'}/{chan}/{tid}"
            LIST_TITLES[u] = title
            eps = epdata_series([(t.get("show") or {}).get("title"), j.get("title"), current_dir_name()])
            minimum = EPDATA_MIN_MINUTES.get(ep_key(eps["tag"])) if eps else None
            if minimum and t.get("duration"):
                mins = t["duration"] / 60
                found, _ = epdata_match(eps, title)
                if mins < minimum and not found:
                    skipped["short"] += 1   # interview, making-of ...: silently
                    continue
                if mins < minimum:
                    print(f"warning: {title!r} ({u}) is {found['F']} of epdata.xml but only "
                          f"{mins:.0f} min long", file=sys.stderr)
            em = ARD_SXEY_RE.search(title)
            if em:
                key = (int(em.group(1)), int(em.group(2)), ard_slug(title), wvariant)
                if key in dup:          # same episode published twice (S05/E20)
                    skipped["duplicate"] += 1
                    continue
                dup.add(key)
                episodes.append(((key[0], key[1], ard_slug(title[em.end():])), u))
            elif kind.startswith("EXTRA"):
                specials.append(u)
            else:
                sm = ARD_EP_RE.search(ard_slug(title))
                if sm:
                    episodes.append(((int(sm.group(1)), int(sm.group(2)), sm.group(3) or ""), u))
                else:
                    specials.append(u)
    episodes.sort()
    print(f"ard: {j.get('title') or show}: {len(episodes) + len(specials)} videos listed; "
          f"numbered: {n_seasons} seasons, {len(episodes)} episodes; "
          f"{len(specials)} without number; skipped {skipped['variant']} AD/DGS versions "
          f"(--variants), {skipped['trailer']} trailers (--trailers), "
          f"{skipped['extra']} extras (--extras)"
          + (f", {skipped['duplicate']} duplicates" if skipped["duplicate"] else "")
          + (f"; {skipped['ov']} original versions (their audio is added by download, --no-ov)"
             if skipped["ov"] else "")
          + (f"; {skipped['short']} short videos not in epdata.xml" if skipped["short"] else ""),
          file=sys.stderr)
    return [u for _, u in episodes] + specials


def ard_play_urls(index_url, trailers=False, extras=False, variants=False):
    try:
        urls = ard_api_play_urls(index_url, trailers, extras, variants)
        if urls:
            return urls
    except Exception as e:
        print(f"warning: ARD API listing failed for {index_url}: {e}; "
              f"falling back to page links + yt-dlp", file=sys.stderr)
    return ard_html_play_urls(index_url, trailers, extras, variants)


def ard_html_play_urls(index_url, trailers=False, extras=False, variants=False):
    """Episodes of an ARD Mediathek series: yt-dlp's flat playlist plus the
    videos linked from all season pages (yt-dlp misses specials). Episode
    numbers come from the URL slug (...-s05-e09); audio description and sign
    language versions are separate videos on ARD (kept only with --variants);
    specials (no episode number) are kept, trailers only with --trailers."""
    from concurrent.futures import ThreadPoolExecutor
    html = http_get(index_url)
    m = ARD_SEASON_RE.search(index_url) or re.search(r'/serie/([a-z0-9-]+)/', index_url)
    show = m.group(1) if m else None
    own = ARD_SEASON_RE.search(index_url)
    seasons = list(dict.fromkeys(m.group(0) for m in ARD_SEASON_RE.finditer(html)
                                 if (show is None or m.group(1) == show)
                                 and not (own and m.group(0) == own.group(0))))
    with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
        pages = [html] + list(ex.map(lambda p: http_get(ARD + p), seasons))
    if len(seasons) > 1:
        print(f"ard: {len(seasons)} season pages", file=sys.stderr)

    found = {}          # key -> (url, slug, entry numbers or None)
    for page in pages:
        for mm in ARD_VIDEO_RE.finditer(page):
            vshow, slug, chan, vid = mm.groups()
            if show and vshow != show:
                continue
            found.setdefault(vid, (ARD + mm.group(0), slug, None))
    yt = ard_ytdlp_entries(index_url)
    n_yt = 0
    for e in yt:
        u = e.get("url") or e.get("webpage_url")
        k = video_key(u)
        n_yt += 1
        if e.get("title"):
            LIST_TITLES[u] = e["title"]
        if k not in found:
            mm = ARD_VIDEO_RE.search(u)
            nums = (e.get("season_number"), e.get("episode_number"))
            slug = mm.group(2) if mm else ""
            if not slug and e.get("title"):      # /video/<id> URLs: use the title
                slug = ard_slug(e["title"])
                if ARD_VARIANT_TITLE_RE.search(e["title"]):
                    slug += "-audiodeskription"     # counts as a version below
                if EXTRA_TITLE_RE.search(e["title"]) and not extras:
                    continue
            found[k] = (u, slug, nums if None not in nums else None)

    episodes, specials, skipped = [], [], {"variant": 0, "trailer": 0}
    for k, (u, slug, nums) in found.items():
        if ARD_VARIANT_RE.search(slug) and not variants:
            skipped["variant"] += 1
            continue
        if re.match(r"trailer(?:-|$)", slug) and not trailers:
            skipped["trailer"] += 1
            continue
        em = ARD_EP_RE.search(slug)
        if em:
            episodes.append(((int(em.group(1)), int(em.group(2)), em.group(3) or ""), u))
        elif nums:
            episodes.append(((int(nums[0]), int(nums[1]), ""), u))
        else:
            specials.append(u)
    episodes.sort()
    print(f"ard: {len(episodes) + len(specials)} videos listed (yt-dlp {n_yt} entries); "
          f"numbered: {len(episodes)} episodes; {len(specials)} without number"
          f", skipped {skipped['variant']} AD/DGS versions (--variants)"
          f" and {skipped['trailer']} trailers (--trailers)", file=sys.stderr)
    urls = [u for _, u in episodes] + specials
    if not urls:
        print(f"warning: no video links found in {index_url}", file=sys.stderr)
    return urls


# ---------------------------------------------------------------- ARTE collections
ARTE_RC_RE = re.compile(r'arte\.tv/(\w\w)/videos/(RC-\d+)')
ARTE_PID_RE = re.compile(r'/videos/(\d{6}-\d{3}-[A-Z])')
ARTE_PLAYLIST = "https://api.arte.tv/api/player/v2/playlist/{lang}/{rc}"
ARTE_CONFIG = "https://api.arte.tv/api/player/v2/config/{lang}/{pid}"
# "Beforeigners - Mörderische Zeiten - Staffel 2 (1/6)", "Mix Tape (3/8)"
TRAILER_TITLE_RE = separate_part_re(r'Trailer|Teaser|Bande-annonce')
# titles that mark extras (skipped unless --extras): Tatort's role-play videos
EXTRA_TITLE_RE = re.compile(r'\bPen\s*&\s*Paper\b', re.I)
ARTE_TITLE_RE = re.compile(r'^(.*?)(?:\s+-\s+Staffel\s+(\d+))?\s*\((\d+)/(\d+)\)\s*$')


def arte_playlist(lang, rc):
    """(title, [(programme id, title, url)]) of an ARTE collection, via the
    player API (the page HTML only holds the first season)"""
    url, items, title = ARTE_PLAYLIST.format(lang=lang, rc=rc), [], None
    while url:
        a = json.loads(http_get(url))["data"]["attributes"]
        title = title or a["metadata"]["title"]
        for it in a.get("items") or []:
            link = (it.get("link") or {}).get("url") or \
                f"https://www.arte.tv/{lang}/videos/{it['providerId']}/"
            items.append((it["providerId"], it.get("title") or "", link))
        url = ((a["metadata"].get("config") or {}).get("nextPage"))
    return title, items


def base_title(title):
    """series title without " - Staffel N" """
    return re.sub(r"\s+-\s+Staffel\s+\d+\s*$", "", title or "").strip()


def arte_play_urls(index_url, trailers=False):
    """Episodes of an ARTE collection (RC-...) including all its season
    sub-collections. Sub-collections are recognised among the RC links of the
    page (which also holds recommendations for other series) by sharing the
    programme-ID series number or the title (without "- Staffel N")."""
    from concurrent.futures import ThreadPoolExecutor
    lang, rc = ARTE_RC_RE.search(index_url).groups()
    html = http_get(index_url)
    title, items = arte_playlist(lang, rc)
    base = re.sub(r"\s+-\s+Staffel\s+\d+\s*$", "", title).strip().lower()
    series_ids = {pid[:6] for pid, _, _ in items}
    subs = [x for x in dict.fromkeys(re.findall(r"RC-\d{6}", html)) if x != rc]

    def get(x):
        try:
            return x, arte_playlist(lang, x)
        except Exception as e:
            print(f"warning: ARTE collection {x}: {e}", file=sys.stderr)
            return x, None
    with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
        results = list(ex.map(get, subs))
    colls = [(rc, title, items)]
    for x, res in results:
        if not res:
            continue
        t, its = res
        tl = (t or "").strip().lower()
        if any(pid[:6] in series_ids for pid, _, _ in its) or \
                (tl.startswith(base) and not tl[len(base):len(base) + 1].isalnum()):
            colls.append((x, t, its))
    colls.sort(key=lambda c: c[0])            # RC numbers follow the season order

    urls, seen, n_trailers, n_numbered, season_nos = [], set(), 0, 0, set()
    for ci, (_, ctitle, its) in enumerate(colls):
        def epno(it):
            m = ARTE_TITLE_RE.match(it[1])
            return int(m.group(3)) if m else 0
        for pid, t, link in sorted(its, key=epno):
            if pid in seen:
                continue
            seen.add(pid)
            if not trailers and TRAILER_TITLE_RE.search(t):
                n_trailers += 1
                continue
            urls.append(link)
            LIST_TITLES[link] = t
            m = ARTE_TITLE_RE.match(t)
            if m:
                n_numbered += 1
                season_nos.add(int(m.group(2)) if m.group(2) else ci + 1)
    names = ", ".join(f"{c[1]} [{len(c[2])}]" for c in colls[1:]) or "-"
    print(f"arte: {base_title(title)}: {len(urls)} videos listed; "
          f"numbered: {len(season_nos)} seasons, {n_numbered} episodes; "
          f"{len(urls) - n_numbered} without number; skipped {n_trailers} trailers (--trailers); "
          f"sub-collections: {names}", file=sys.stderr)
    if not urls:
        print(f"warning: no video links found in {index_url}", file=sys.stderr)
    return urls


def is_video_url(url):
    """URL of a single video (not an index page)?"""
    return bool(ARTE_PID_RE.search(url) or re.search(r"ardmediathek\.de/video/", url)
                or DIRECT_RE.search(url))


def index_play_urls(index_url, trailers=False, extras=False, variants=False):
    if not re.match(r"https?://", index_url):
        raise SystemExit(f"error: not an http(s) URL: {index_url!r}")
    if is_video_url(index_url):             # a single video, e.g. a movie
        print(f"single video: {index_url}", file=sys.stderr)
        return [index_url]
    if ARTE_RC_RE.search(index_url):
        return arte_play_urls(index_url, trailers)
    if "ardmediathek.de/" in index_url:
        return ard_play_urls(index_url, trailers, extras, variants)
    return zdf_play_urls(index_url, trailers, extras)


# ---------------------------------------------------------------- info
def info_name(e, a=None):
    """display name of a state entry: its file, else the name it would get"""
    if e.get("file"):
        return Path(e["file"]).stem
    m = e.get("meta")
    if m:
        try:
            return output_stem(m, e.get("url") or "", a=a, notes=[])[0]
        except Exception:
            return m.get("title") or e.get("url")
    return with_name(e.get("url"), name=e.get("list_title")) or "?"


def info_flags(e):
    """[mkv:downloaded nfo:written images:N] of a state entry"""
    f = e.get("file")
    stem = Path(f).stem if f else None
    mkv = "downloaded" if f and Path(f).exists() else "-"
    nfo = "written" if e.get("nfo") and Path(e["nfo"]).exists() else "-"
    imgs = [p for p in Path(".").glob(glob_escape(stem) + "-*") if p.suffix.lower() in
            (".jpg", ".jpeg", ".png", ".webp")] if stem else []
    return f"[mkv:{mkv} nfo:{nfo} images:{len(imgs) or '-'}]"


def glob_escape(s):
    return re.sub(r"([*?\[])", r"[\1]", s)


def info_cmd(a):
    """status of this directory's series (00from.txt) from the state file;
    creates it (listing + all .nfo data) if missing; --refresh lists the
    index pages again and fetches data of new episodes; --update moves
    "new" episodes to "current" """
    from concurrent.futures import ThreadPoolExecutor
    st = a.state
    created = not Path(STATE_FILE).exists()
    if created or a.refresh:
        print(("creating " if created else "refreshing ") + STATE_FILE, file=sys.stderr)
        urls = list_index_urls(a)
        listed = [u for u in not_ignored(urls, st)]
        todo = [u for u in listed if not (st.ep(u) or {}).get("meta") or avail_stale(st.ep(u))]
    else:
        listed, todo = [], []
    # older state files: entries of listed episodes without stored .nfo data
    if not created and not a.refresh:
        keys = set()
        for v in st.data["series"].values():
            keys |= set(v.get("episodes") or [])
        todo = [e["url"] for k, e in st.data["episodes"].items()
                if k in keys and e.get("url") and not e.get("ignored")
                and e.get("status") != "expired" and (not e.get("meta") or avail_stale(e))]
    if todo:
        print(f"fetching .nfo data of {len(todo)} videos (yt-dlp, one after the other)", file=sys.stderr)

        def one(u):
            try:
                e = st.ep(u) or {}
                m = None if e.get("meta") else ytdlp_meta(u)
                av = availability(u, e.get("added")) if avail_stale(e) else None
                return u, m, av, None
            except Exception as ex:
                return u, None, None, ex
        with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
            for n, (u, m, av, err) in enumerate(ex.map(one, todo), 1):
                if err:
                    msg = describe_error(err) if not isinstance(err, YtdlpError) else \
                        "yt-dlp failed: " + friendly_ytdlp(ytdlp_error(str(err)) or str(err))
                    print(f"warning: {with_name(u, st)}: {msg}", file=sys.stderr)
                    continue
                if m:
                    store_meta(st, u, m)
                if av is not None:
                    st.set_ep(u, avail=av, avail_v=AVAIL_VERSION)
                if n % 20 == 0:
                    st.save()
                    print(f"  {n}/{len(todo)}", file=sys.stderr)
    if a.update:
        moved = 0
        for e in st.data["episodes"].values():
            if e.get("status") == "new":
                e["status"] = "current"
                moved += 1
        if moved:
            st.log("update", moved=moved)
            print(f"--update: {moved} new episodes are now current", file=sys.stderr)
    st.save()
    info_print(st, a)
    return 0


def info_print(st, a):
    a.offline = True                    # names: no page fetches
    eps = st.data["episodes"]
    listed = set()
    for v in st.data["series"].values():
        listed |= set(v.get("episodes") or [])
    for iu, v in st.data["series"].items():
        print(f"{v.get('summary') or iu}  (listed {str(v.get('updated') or '?')[:16]})")
    act = {k: e for k, e in eps.items() if not e.get("ignored")}
    stat = {s: [k for k, e in act.items() if (e.get("status") or "current") == s]
            for s in ("new", "current", "expired")}
    numbered = sum(1 for e in act.values() if (e.get("meta") or {}).get("episode_number") is not None)
    down = sum(1 for e in act.values() if e.get("file") and Path(e["file"]).exists())
    nfos = sum(1 for e in act.values() if e.get("nfo") and Path(e["nfo"]).exists())
    print(f"episodes: {len(act)} known ({len(listed & set(act))} listed now): "
          f"{len(stat['new'])} new, {len(stat['current'])} current, {len(stat['expired'])} expired; "
          f"{len(eps) - len(act)} ignored; {numbered} numbered, "
          f"{sum(1 for e in act.values() if e.get('meta')) - numbered} without number; "
          f"{down} downloaded ({nfos} .nfo), {len(act) - down} not downloaded")

    def section(title, items):
        if items:
            print(f"\n{title} ({len(items)}):")
            for line in items:
                print("  " + line)

    def bc(e):
        t = parse_time((e.get("avail") or {}).get("mediathekbroadcast"))
        return f" broadcast {t.astimezone():%Y-%m-%d %H:%M}" if t else ""
    section("new", sorted(f"{info_name(act[k], a)} {info_flags(act[k])}{bc(act[k])}" for k in stat["new"]))
    soon = utcnow().timestamp() + 48 * 3600
    exp = []
    for k in stat["new"] + stat["current"]:
        until = parse_time((act[k].get("avail") or {}).get("mediathekuntil"))
        if until and until.timestamp() <= soon:
            past = " (end date passed; --refresh)" if until <= utcnow() else ""
            gone = " (not listed anymore)" if act[k].get("unlisted") else ""
            exp.append((until, f"{until.astimezone():%Y-%m-%d %H:%M}  {info_name(act[k], a)} "
                               f"{info_flags(act[k])}{past}{gone}"))
    section("expiring within 48 hours", [x for _, x in sorted(exp)])
    section("expired but downloaded", sorted(
        f"{info_name(act[k], a)} {info_flags(act[k])}" for k in stat["expired"]
        if act[k].get("file") and Path(act[k]["file"]).exists()))
    known = {Path(e["file"]).name for e in eps.values() if e.get("file")}
    section("untracked", sorted(p.name for p in Path(".").glob("*.mkv") if p.name not in known))


# ---------------------------------------------------------------- list-validate
# Expected "list" results (order does not matter, compared by video ID).
# Regenerate an entry with
#   mttool.py list-validate --print-current
VALIDATE = {
    # long-running series: number = minimum count of episodes
    # (the short show URL is resolved via its "Zu den Staffeln" series link)
    "https://www.ardmediathek.de/inallerfreundschaft": 1155,
    # 6 episodes; the 6 "Originalversion" items are not listed (their audio
    # is added by download)
    "https://www.ardmediathek.de/serie/sherlock/staffel-1/Y3JpZDovL3dkci5kZS9vbmUvc2hlcmxvY2s/1": [
        "https://www.ardmediathek.de/video/Y3JpZDovL3dkci5kZS9CZWl0cmFnLXNvcGhvcmEtMzZlNTVkYzUtZGM0Mi00MTRmLTg1MDEtYWZkN2Q4YmQ0YWI4",
        "https://www.ardmediathek.de/video/Y3JpZDovL3dkci5kZS9CZWl0cmFnLXNvcGhvcmEtOWU1ZDYxNDgtMWZkMC00NzhiLTlhM2MtNDFlMWJlMDhiY2Jk",
        "https://www.ardmediathek.de/video/Y3JpZDovL3dkci5kZS9CZWl0cmFnLXNvcGhvcmEtMmVhMzRkZjktYTBkOS00NjZiLThjMjgtY2U2MmZhNjUyMzc5",
        "https://www.ardmediathek.de/video/Y3JpZDovL3dkci5kZS9CZWl0cmFnLXNvcGhvcmEtM2UzOTRjYTgtYTc4ZS00YTAzLWJkZDMtYTNlNGQ4ZTA4Yzlj",
        "https://www.ardmediathek.de/video/Y3JpZDovL3dkci5kZS9CZWl0cmFnLXNvcGhvcmEtZTg5NTFiZDEtNDZmNC00ZTQ1LWIyN2MtMmZlNGI1NzE5MmFi",
        "https://www.ardmediathek.de/video/Y3JpZDovL3dkci5kZS9CZWl0cmFnLXNvcGhvcmEtMTNjYTA2ZjQtNGJiZS00ZTk0LWI1ZTgtYjBiMTQ1NjBjMTQz",
    ],
    "https://www.zdf.de/james-bond-filme-collection-100": [
        "https://www.zdf.de/play/filme/james-bond-007---der-spion-der-mich-liebte-movie-100/james-bond-007---der-spion-der-mich-liebte-100",
        "https://www.zdf.de/play/filme/james-bond-007---im-geheimdienst-ihrer-majestaet-movie-100/james-bond-007---im-geheimdienst-ihrer-majestaet-102",
        "https://www.zdf.de/play/filme/james-bond-007---goldfinger-movie-100/james-bond-007---goldfinger-102",
        "https://www.zdf.de/play/filme/james-bond-007---skyfall-movie-100/james-bond-007---skyfall-102",
        "https://www.zdf.de/play/filme/james-bond-007---goldeneye-movie-100/james-bond-007---goldeneye-102",
        "https://www.zdf.de/play/filme/james-bond-007---casino-royale-movie-102/james-bond-007---casino-royale-104",
        "https://www.zdf.de/play/filme/james-bond-007---ein-quantum-trost-movie-100/james-bond-007---ein-quantum-trost-102",
        "https://www.zdf.de/play/filme/james-bond-007---spectre-movie-100/james-bond-007---spectre-102",
        "https://www.zdf.de/play/filme/james-bond-007---der-morgen-stirbt-nie-movie-100/james-bond-007---der-morgen-stirbt-nie-102",
        "https://www.zdf.de/play/filme/james-bond-007---die-welt-ist-nicht-genug-movie-100/james-bond-007---die-welt-ist-nicht-genug-102",
        "https://www.zdf.de/play/filme/james-bond-007---stirb-an-einem-anderen-tag-movie-100/james-bond-007---stirb-an-einem-anderen-tag-102",
        "https://www.zdf.de/play/filme/james-bond-007---der-hauch-des-todes-movie-100/james-bond-007---der-hauch-des-todes-100",
        "https://www.zdf.de/play/filme/james-bond-007---lizenz-zum-toeten-movie-100/james-bond-007---lizenz-zum-toeten-100",
        "https://www.zdf.de/play/filme/james-bond-007---leben-und-sterben-lassen-movie-100/james-bond-007---leben-und-sterben-lassen-100",
        "https://www.zdf.de/play/filme/james-bond-007---der-mann-mit-dem-goldenen-colt-movie-100/james-bond-007---der-mann-mit-dem-goldenen-colt-102",
        "https://www.zdf.de/play/filme/james-bond-007---moonraker---streng-geheim-movie-100/james-bond-007---moonraker---streng-geheim-100",
        "https://www.zdf.de/play/filme/james-bond-007---in-toedlicher-mission-movie-100/james-bond-007---in-toedlicher-mission-100",
        "https://www.zdf.de/play/filme/james-bond-007---octopussy-movie-100/james-bond-007---octopussy-102",
        "https://www.zdf.de/play/filme/james-bond-007---im-angesicht-des-todes-movie-100/james-bond-007---im-angesicht-des-todes-102",
        "https://www.zdf.de/play/filme/james-bond-007---jagt-dr-no-movie-100/james-bond-007---jagt-dr-no-102",
        "https://www.zdf.de/play/filme/james-bond-007---liebesgruesse-aus-moskau-movie-100/james-bond-007---liebesgruesse-aus-moskau-102",
        "https://www.zdf.de/play/filme/james-bond-007---feuerball-movie-100/james-bond-007---feuerball-102",
        "https://www.zdf.de/play/filme/james-bond-007---man-lebt-nur-zweimal-movie-100/james-bond-007---man-lebt-nur-zweimal-102",
        "https://www.zdf.de/play/filme/james-bond-007---diamantenfieber-movie-100/james-bond-007---diamantenfieber-102",
        "https://www.zdf.de/play/filme/james-bond-007---sag-niemals-nie-movie-100/james-bond-007---sag-niemals-nie-100",
    ],
    "https://www.zdf.de/serien/ludwig-moerderische-raetsel-100": [
        "https://www.zdf.de/play/serien/ludwig-moerderische-raetsel-100/ludwig---moerderische-raetsel-ein-hilferuf-aus-cambridge-100",
        "https://www.zdf.de/play/serien/ludwig-moerderische-raetsel-100/ludwig---moerderische-raetsel-wo-steckt-peter-williams-100",
        "https://www.zdf.de/play/serien/ludwig-moerderische-raetsel-100/ludwig---moerderische-raetsel-stadtfuehrung-mit-todesfolge-100",
        "https://www.zdf.de/play/serien/ludwig-moerderische-raetsel-100/ludwig---moerderische-raetsel-das-baustellen-rueckwaerts-schachmatt-100",
        "https://www.zdf.de/play/serien/ludwig-moerderische-raetsel-100/ludwig---moerderische-raetsel-mord-von-geisterhand-100",
        "https://www.zdf.de/play/serien/ludwig-moerderische-raetsel-100/ludwig---moerderische-raetsel-lucy-das-blutige-messer-und-eine-leiche-100",
    ],
    "https://www.zdf.de/serien/doppelhaushaelfte-102": [
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/chancengleichheit-102",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/gut-fuer-die-nachbarschaft-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/schall-und-rauch-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/brian-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/vorrundenaus-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/die-kamera-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/mediation-102",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/schoenebuntefelde-achtteilige-comedyserie-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/frida-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/golfkrieg-102",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/verpasste-chancen-110",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/amour-fou-106",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/invasion-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/meta-110",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/werwolf-mafia-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/nacht-in-finsterfelde-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/gender-pay-gap-104",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/die-zone-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/hausaufgaben-106",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/omerta-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/immer-aerger-mit-oma-thuy-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/vaeter-102",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/work-life-balance-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/der-traum-ist-aus-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/der-switch-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/neue-nachbarn-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/roccos-rache-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/ortsversteher-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/therapie-102",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/tausend-mal-beruehrt-112",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/cultural-heritage-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/money-talks-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/schoene-bescherung-110",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/daily-drama-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/erben-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/musical-102",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/zurueck-in-die-gegenwart-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/ueberfall-120",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/mann-aus-schoenefelde-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/ufo-110",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/fahrerlaubnis-104",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/roadtrip-100",
        "https://www.zdf.de/play/serien/doppelhaushaelfte-102/das-ende-108",
    ],
    "https://www.ardmediathek.de/serie/babylon-berlin/staffel-1/Y3JpZDovL2Rhc2Vyc3RlLmRlL2JhYnlsb24tYmVybGlu/1": [
        # 49 episodes S01E01..S05E09 (S05E09: documentary) + 3 specials; compared by ID
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9kZmM3MWZjNS1iNzRlLTRhNzktODVhYy1jOTczYjBiZWMyNWRfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8zYTc4YzI5Mi1mMTRiLTQxY2ItOGJkZi1iOWVjM2NlMzFhNDBfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS85Y2VmZGM5OC1lN2JkLTRhYTctOTQ3YS00NDRhNmRkNDVlM2FfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9kMjYxYzNhYi03YmM5LTQ3MGYtOTcyNC1iYzcxYzk3OWRjN2JfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8yZjlkN2JkNC1hZTk2LTRhNzItYThjMC1lYTgwNDUwNzBlNjJfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS80YWY0NGFlMS0yYWM1LTQ2NjQtODg3ZS1kZjAzM2Y0NTZmNDNfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8wMWQzYmQ4YS02N2Y3LTQ2NDgtYWE0OC01MDA0YjJiNjEyYWZfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9hZDg0MzhkOC1jYzQxLTRmMDEtODZhYS1mMWIwNjllZTU2ZmJfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS83NjlkNjZkOC1iNjM2LTQyNmItODNmZC0yZjkxZDI5MGI4MWFfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS80YzE0NjYyZS1iNGQ3LTRiZWEtOGQ3MS03MmEzNGYzYzg4NGNfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS82NzhlZWIzZi01MmVmLTRkMjMtYjg0Ny02YWY3YzI4YWU1MzVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9mNjY5OThkYi1lN2YwLTRiMTMtYTU3Ni03NjRmYzQzZWNlZGRfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS85YzVmNmIxMS0zNDYzLTQxN2EtOTFkNS01MGQxMzA0ZWMwYmRfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS80NGJjNWM3MS1kNmRlLTRiYmItODA1Yi04MzIyMDY0ODc4NmVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8wNGZlZTc1ZS0yOTE1LTQyZjEtYTE4Yi1mNWM3OWFlZTZiZjFfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8xYjI4Mzg3YS1mZGMxLTQxMDktOWFhMS02NzAzNDgxMjcxMjRfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9jZGU1MmVlNy02YjM3LTQ3ZWItYmFjZC0zYmY0ZWU1YzljMDVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS84MzUxZTYwZC1lMjMwLTQyODctYTU2ZC1lNDE1MTkxNjNiNjBfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9hY2YyYTQyOS0zMjNmLTRiYzAtYTJmYS1kMGZjZWFjYzkxZGVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8xOGIzM2ZiNy1iYzcyLTQ3ZDktYWY2Ni04NGUyMGIyMDM4NWZfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8xNmJmNjEzNC1jMmZhLTRkYjMtYjdlOS04NDNkNzgwMjY4OGRfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS85ZmUxZDFmYS1lMjA1LTQ5MzktYjM4Mi05MzI2YjM5ZDlmMmNfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9mNzNiODQ2Yy00MWRlLTQyMTUtOWQwYi05MWFlMmNlNGZjMzlfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9iMGQ1NTBiYS04YjVkLTQ4OTAtOGYyYi1iMTg2MjAyNmE4MjFfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9mYzUyODljYi0xYjZkLTQyN2ItODI5MS1lZjE2NzAzMzQwMDVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS84YjdhZTlkZS03NDUzLTQ1ZjctYWJlZi01MDgwNGNhMzExMDdfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8yZTc4OTNlOS1hZDY2LTQwMDgtODA3OC1hYmQxOTEzMzI0MzlfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS84NTNjNGFmMS1jMGEyLTQzNmMtYTU5Mi00YmQzZDdjMzFiODFfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9jYWFkY2E2My00YzUxLTRiNmMtYmY1NS1mN2ZkMTllNWNmZTlfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9kNTQ5MThiYS02OTkwLTQzMjktOTEzYy04OWRiMzhmMjE4MGVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8wNTc3ZmY5YS03YTBkLTQ4ZjItYmE3Yi1iMDMyYWViYzA1ZGNfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS83M2VjNDc5NS1jNzY0LTQxMGItOWVkYS02NjMxMmY0MWRhYmFfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9mYjBlMTg5Mi02MTkyLTRhYWQtYTJjMS0xMmM4YTI5NTBjMzNfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS83MjA0Njg5ZS0yOGI1LTRlNjgtODYwMS0xOTJiNjkzYjUzM2JfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS80NTk5NzI4NS0yNDM4LTQ5YzEtYjE0YS0xZGY4MTY1MTZmN2NfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9lZTBmZTZhZi1lM2U5LTQzMjAtODIwNC1iZmQ5NmIzYjk5ZWVfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8zOTFlMjE3MS1lYjA3LTRmYjktYTEzZi0zMTg2NWJmNTIyYTBfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9lMzI5YzYyZi1mN2E5LTQwMmItODQ2Mi00MDM5ZGVjNjI5NzhfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9jMjRmOThmZi1iYjQ4LTRjZmQtODRiYi0zNGYyYzM0MTM1NzJfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS8zNzg3ZDNhYS1jZGZmLTQ5N2UtYTkwZC0xYTViMWZiNDRmNmNfZ2FuemVTZW5kdW5n",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEX2I3NWI0M2E1LTUyNTgtNDczMi1hZmUxLTAzYTkzYzNhNDg2MF9nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEXzJhZWVhZjY3LWZmNDQtNGFjMy04MjI3LTVkZTE0MjRhZWMyZV9nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEXzVmYTZmYjViLTZjODUtNDRjYS1hNDUwLWFjMTIwYzIzYjFlN19nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEXzRkYWYyZGQ1LTMxMmEtNGU4Zi05ZTRhLTMwYjQ1MTU5NmM0ZF9nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEX2QyMjczMDRmLWMyYzctNDYzNC1iYmYzLWE5OTZlNTAxZDE3N19nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEX2Q4ZGM1ODYzLWE2NDUtNDgxNy04Y2VmLTNjYzYyZmY1NzdlYl9nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEXzhjYzZkMTljLWM2YmQtNDcyZi1iODQ5LTEzNmI5ZDdlYjExYV9nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL2FyZC5kZS9wbGFuQVJEXzU2NTVlMzExLWVlYzUtNGExYy05OGZiLThmZDA3Mjc3ZTEwMF9nYW56ZVNlbmR1bmc",
        "https://www.ardmediathek.de/video/Y3JpZDovL3N3ci5kZS9hZXgvbzIzNDkyMDY",
    ],
    "https://www.arte.tv/de/videos/RC-028051/mix-tape/": [
        "https://www.arte.tv/de/videos/129329-001-A/",
        "https://www.arte.tv/de/videos/129329-002-A/",
        "https://www.arte.tv/de/videos/129329-003-A/",
        "https://www.arte.tv/de/videos/129329-004-A/",
        "https://www.arte.tv/de/videos/129329-005-A/",
        "https://www.arte.tv/de/videos/129329-006-A/",
        "https://www.arte.tv/de/videos/129329-007-A/",
        "https://www.arte.tv/de/videos/129329-008-A/",
    ],
    "https://www.arte.tv/de/videos/RC-027966/beforeigners-moerderische-zeiten/": [
        "https://www.arte.tv/de/videos/129848-001-A/",
        "https://www.arte.tv/de/videos/129848-002-A/",
        "https://www.arte.tv/de/videos/129848-003-A/",
        "https://www.arte.tv/de/videos/129848-004-A/",
        "https://www.arte.tv/de/videos/129848-005-A/",
        "https://www.arte.tv/de/videos/129848-006-A/",
        "https://www.arte.tv/de/videos/129848-007-A/",
        "https://www.arte.tv/de/videos/129848-008-A/",
        "https://www.arte.tv/de/videos/129848-009-A/",
        "https://www.arte.tv/de/videos/129848-010-A/",
        "https://www.arte.tv/de/videos/129848-011-A/",
        "https://www.arte.tv/de/videos/129848-012-A/",
    ],
    "https://www.arte.tv/de/videos/RC-027513/twin-peaks/": [
        # Staffel 1 (8), Staffel 2 (22), The Return (18)
        "https://www.arte.tv/de/videos/044639-001-A/",
        "https://www.arte.tv/de/videos/044639-002-A/",
        "https://www.arte.tv/de/videos/044639-003-A/",
        "https://www.arte.tv/de/videos/044639-004-A/",
        "https://www.arte.tv/de/videos/044639-005-A/",
        "https://www.arte.tv/de/videos/044639-006-A/",
        "https://www.arte.tv/de/videos/044639-007-A/",
        "https://www.arte.tv/de/videos/044639-008-A/",
        "https://www.arte.tv/de/videos/044639-009-A/",
        "https://www.arte.tv/de/videos/044639-010-A/",
        "https://www.arte.tv/de/videos/044639-011-A/",
        "https://www.arte.tv/de/videos/044639-012-A/",
        "https://www.arte.tv/de/videos/044639-013-A/",
        "https://www.arte.tv/de/videos/044639-014-A/",
        "https://www.arte.tv/de/videos/044639-015-A/",
        "https://www.arte.tv/de/videos/044639-016-A/",
        "https://www.arte.tv/de/videos/044639-017-A/",
        "https://www.arte.tv/de/videos/044639-018-A/",
        "https://www.arte.tv/de/videos/044639-019-A/",
        "https://www.arte.tv/de/videos/044639-020-A/",
        "https://www.arte.tv/de/videos/044639-021-A/",
        "https://www.arte.tv/de/videos/044639-022-A/",
        "https://www.arte.tv/de/videos/044639-023-A/",
        "https://www.arte.tv/de/videos/044639-024-A/",
        "https://www.arte.tv/de/videos/044639-025-A/",
        "https://www.arte.tv/de/videos/044639-026-A/",
        "https://www.arte.tv/de/videos/044639-027-A/",
        "https://www.arte.tv/de/videos/044639-028-A/",
        "https://www.arte.tv/de/videos/044639-029-A/",
        "https://www.arte.tv/de/videos/044639-030-A/",
        "https://www.arte.tv/de/videos/126177-001-A/",
        "https://www.arte.tv/de/videos/126177-002-A/",
        "https://www.arte.tv/de/videos/126177-003-A/",
        "https://www.arte.tv/de/videos/126177-004-A/",
        "https://www.arte.tv/de/videos/126177-005-A/",
        "https://www.arte.tv/de/videos/126177-006-A/",
        "https://www.arte.tv/de/videos/126177-007-A/",
        "https://www.arte.tv/de/videos/126177-008-A/",
        "https://www.arte.tv/de/videos/126177-009-A/",
        "https://www.arte.tv/de/videos/126177-010-A/",
        "https://www.arte.tv/de/videos/126177-011-A/",
        "https://www.arte.tv/de/videos/126177-012-A/",
        "https://www.arte.tv/de/videos/126177-013-A/",
        "https://www.arte.tv/de/videos/126177-014-A/",
        "https://www.arte.tv/de/videos/126177-015-A/",
        "https://www.arte.tv/de/videos/126177-016-A/",
        "https://www.arte.tv/de/videos/126177-017-A/",
        "https://www.arte.tv/de/videos/126177-018-A/",
    ],
}


def list_validate(print_current=False):
    failed = 0
    current = {}
    for index_url, expected in VALIDATE.items():
        try:
            got = index_play_urls(index_url)
        except Exception as e:
            print(f"FAIL  {index_url}: {e}")
            failed += 1
            continue
        current[index_url] = got
        if isinstance(expected, int):
            n = len(set(map(video_key, got)))
            current[index_url] = n
            if n < expected or n != len(got):
                failed += 1
                print(f"FAIL  {index_url}  (expected at least {expected}, got {n}"
                      f"{', with duplicates' if n != len(got) else ''})")
            else:
                print(f"OK    {index_url}  ({n} URLs, at least {expected})")
            continue
        # compare by video ID (last path component), so URL spellings may differ
        gk = {video_key(u): u for u in got}
        ek = {video_key(u): u for u in expected}
        missing = sorted(ek[k] for k in set(ek) - set(gk))
        extra = sorted(gk[k] for k in set(gk) - set(ek))
        dups = len(got) - len(gk)
        if missing or extra or dups:
            failed += 1
            print(f"FAIL  {index_url}  (expected {len(set(expected))}, got {len(set(got))})")
            for u in missing:
                print(f"   missing: {u}")
            for u in extra:
                print(f"   extra  : {u}")
            if dups:
                print(f"   {dups} duplicate video(s) in output")
        else:
            print(f"OK    {index_url}  ({len(got)} URLs)")
    if print_current:
        print("VALIDATE = {")
        for k, v in current.items():
            if isinstance(v, int):
                print(f"    {k!r}: {v},")
                continue
            print(f"    {k!r}: [")
            for u in v:
                print(f"        {u!r},")
            print("    ],")
        print("}")
    print(f"{len(VALIDATE) - failed} ok, {failed} failed")
    return 1 if failed else 0


# ---------------------------------------------------------------- local state
STATE_FILE = ".mttool.json"
OLD_STATE_FILES = (".mediathek_mkv.json",)    # renamed to STATE_FILE when found


def migrate_state_file():
    """rename the state file of the old script name in the current directory"""
    for old in OLD_STATE_FILES:
        if not Path(old).exists():
            continue
        if Path(STATE_FILE).exists():
            print(f"warning: both {old} and {STATE_FILE} exist; using {STATE_FILE}", file=sys.stderr)
        else:
            os.replace(old, STATE_FILE)
            print(f"renamed: {old} -> {STATE_FILE}", file=sys.stderr)
FROM_FILE = "00from.txt"            # the series URLs of this directory (list-* default)


def from_file_urls():
    """URLs in 00from.txt of the current directory: one index page of the
    series per line (first word; empty lines and # comments ignored)"""
    urls = []
    try:
        for line in Path(FROM_FILE).read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line.split()[0])
    except OSError:
        pass
    if not urls:
        sys.exit(f"no URL given and no {FROM_FILE} with one in this directory")
    return list(dict.fromkeys(urls))


def list_index_urls(a):
    """play URLs of all index pages of a.index_urls, in their order, each
    video once; the state remembers each index page's list (and its summary
    line); episodes listed before but not now are checked (check_vanished)"""
    urls, seen = [], set()
    before = set()
    if a.state:
        for v in a.state.data["series"].values():
            before |= set(v.get("episodes") or [])
        # not listed anymore at an earlier run but yt-dlp still found them
        before |= {k for k, e in a.state.data["episodes"].items() if e.get("unlisted")}
    for iu in a.index_urls:
        if len(a.index_urls) > 1:
            print(f"=== index {iu}", file=sys.stderr)
        if a.state:                     # ZDF /filme: movie page -> play URL cache
            ZDF_MOVIE_CACHE.clear()
            ZDF_MOVIE_CACHE.update(a.state.data.get("zdf_movies") or {})
        with CaptureStderr() as cap:
            got = index_play_urls(iu, a.trailers, a.extras, a.variants)
        if a.state and ZDF_MOVIE_CACHE != (a.state.data.get("zdf_movies") or {}):
            a.state.data["zdf_movies"] = dict(ZDF_MOVIE_CACHE)
            a.state.dirty = True
        if a.state and not getattr(a, "dry_run", False) and a.cmd != "list-title":
            a.state.update_series(iu, got)
            for u in got:
                e = a.state.data["episodes"].get(video_key(u))
                if e is not None and LIST_TITLES.get(u) and e.get("list_title") != LIST_TITLES[u]:
                    e["list_title"] = LIST_TITLES[u]
                    a.state.dirty = True
            summ = [l for l in cap.text.splitlines() if " videos listed" in l]
            if summ:
                a.state.data["series"][iu.split("#")[0]]["summary"] = summ[-1]
            a.state.save()
        for u in got:
            if video_key(u) not in seen:
                seen.add(video_key(u))
                urls.append(u)
    if len(a.index_urls) > 1:
        print(f"=== {len(urls)} videos from {len(a.index_urls)} index pages", file=sys.stderr)
    if a.state and not getattr(a, "dry_run", False) and a.cmd != "list-title":
        for k in seen:
            e = a.state.data["episodes"].get(k)
            if e and e.pop("unlisted", None):
                a.state.dirty = True
        check_vanished(a.state, before, seen)
        a.state.save()
    return urls


class CaptureStderr:
    """copy of what is written to stderr inside the with block (still shown)"""
    def __enter__(self):
        self.orig, self.parts = sys.stderr, []
        outer = self

        class Tee:
            def write(self, t):
                outer.parts.append(t)
                return outer.orig.write(t)

            def __getattr__(self, n):
                return getattr(outer.orig, n)
        sys.stderr = Tee()
        return self

    def __exit__(self, *exc):
        sys.stderr = self.orig
        self.text = "".join(self.parts)
        return False


def parse_time(t):
    """aware datetime of an ISO time string, or None"""
    import datetime
    if not t:
        return None
    t = t.strip().replace("Z", "+00:00")
    t = re.sub(r"(\.\d{6})\d+", r"\1", t)
    try:
        d = datetime.datetime.fromisoformat(t)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def utcnow():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc)


def check_vanished(st, before, listed):
    """episodes (new/current, not ignored) that index pages listed before but
    not now: expired if their Mediathek end date has passed, else ask yt-dlp
    whether the video is still there (stays, or expired) and report"""
    for k in sorted(before - listed):
        e = st.data["episodes"].get(k)
        if not e or e.get("ignored") or e.get("status") == "expired":
            continue
        name = with_name(e.get("url"), st, e.get("file")) or k
        until = parse_time((e.get("avail") or {}).get("mediathekuntil"))
        if until and until <= utcnow():
            e["status"], e["expired"] = "expired", now_iso()
            e.pop("unlisted", None)
            st.log("expired", url=e.get("url"), file=e.get("file"), until=until.isoformat())
            print(f"expired: {name} (as scheduled, {until.astimezone():%Y-%m-%d %H:%M})", file=sys.stderr)
            st.dirty = True
            continue
        why = f"available until {until.astimezone():%Y-%m-%d %H:%M}" if until else "no end date known"
        r = ytdlp_run(["yt-dlp", "--encoding", "utf-8", "--no-playlist", "--no-warnings",
                            "--print", "id", e.get("url") or ""], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
        if r.returncode == 0 and r.stdout.strip():
            e["unlisted"] = e.get("unlisted") or now_iso()
            st.dirty = True
            print(f"diagnostic: {name}: not listed anymore ({why}), but yt-dlp still finds it; "
                  f"kept as {e.get('status') or 'current'}", file=sys.stderr)
        else:
            err = ytdlp_error(r.stderr) or f"rc {r.returncode}"
            e["status"], e["expired"] = "expired", now_iso()
            e.pop("unlisted", None)
            st.log("expired", url=e.get("url"), file=e.get("file"), reason=err)
            print(f"diagnostic: {name}: not listed anymore ({why}), yt-dlp: {err} -> expired",
                  file=sys.stderr)
            st.dirty = True


def now_iso():
    import datetime
    return datetime.datetime.now().isoformat(timespec="seconds")


class State:
    """.mttool.json (formerly .mediathek_mkv.json) in the current directory:
    series   {index URL: {"episodes": [video keys], "updated": time}}
    episodes {video key: {"url", "file" (MKV name), "nfo", "is_episode",
                          "downloaded" (time), "metadata" (time)}}
    log      [{"time", "event", ...}]
    settings {"ov_lang": remembered --ov-lang}
    Episodes also keep "meta" (yt-dlp fields for the .nfo, META_FIELDS),
    "avail" (availability()), "status" new|current|expired (missing: current,
    from older versions), "added", "expired" (times); series entries keep
    "summary" (the listing's summary line)."""

    def __init__(self, path=STATE_FILE):
        self.path = Path(path)
        self.data = {"version": 1, "series": {}, "episodes": {}, "log": []}
        self.dirty = False
        if self.path.exists():
            try:
                d = json.loads(self.path.read_text(encoding="utf-8"))
                for k, v in self.data.items():
                    d.setdefault(k, v)
                self.data = d
            except Exception as e:
                bad = self.path.with_name(self.path.name + ".bad")
                print(f"warning: {self.path} unreadable ({e}); kept as {bad.name}, starting anew",
                      file=sys.stderr)
                os.replace(self.path, bad)

    def ep(self, url):
        return self.data["episodes"].get(video_key(url))

    def set_ep(self, url, **kw):
        if video_key(url) not in self.data["episodes"]:     # never seen before
            kw = {"status": "new", "added": now_iso(), **kw}
        e = self.data["episodes"].setdefault(video_key(url), {})
        e["url"] = url
        e.update({k: v for k, v in kw.items() if v is not None})
        self.dirty = True

    def log(self, event, **kw):
        self.data["log"].append({"time": now_iso(), "event": event,
                                 **{k: v for k, v in kw.items() if v is not None}})
        self.dirty = True

    def update_series(self, index_url, urls):
        """remember which episodes a series URL lists; log added/removed ones"""
        key = index_url.split("#")[0]
        keys = list(dict.fromkeys(video_key(u) for u in urls))
        old = self.data["series"].get(key)
        if old is None:
            self.log("series added", series=key, episodes=len(keys))
        else:
            before = set(old.get("episodes") or [])
            for u in urls:
                if video_key(u) not in before:
                    e = self.ep(u) or {}
                    self.log("episode added", series=key, url=u, file=e.get("file"))
                    print(f"new episode: {with_name(u, self, e.get('file'))}", file=sys.stderr)
            for k in before - set(keys):
                e = self.data["episodes"].get(k) or {}
                self.log("episode removed", series=key, url=e.get("url") or k, file=e.get("file"))
                print(f"removed from the Mediathek: {with_name(e.get('url'), self, e.get('file')) or k}",
                      file=sys.stderr)
        for u in urls:
            if not self.ep(u):
                self.set_ep(u)
        self.data["series"][key] = {"episodes": keys, "updated": now_iso()}
        self.dirty = True

    def save(self):
        if not self.dirty:
            return
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(self.data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)
        self.dirty = False


# ---------------------------------------------------------------- output names
def output_stem(info, url, ep=None, a=None, notes=None):
    """(file name without .mkv, [older names]) for a yt-dlp info dict; series
    in epdata.xml: F<number>.<title>.<SssEee> (older: the Mediathek name)"""
    stem, legacy = mediathek_stem(info, url, ep)
    epd = epdata_for(info, url, a, notes) if not getattr(a, "no_epdata", False) else None
    if epd:
        return epdata_stem(epd[1]), [stem] + legacy
    if None in (ep or episode_info(info, url))[1:]:
        # a movie: name.<year>, so scrapers find films with common titles
        ty = re.search(r"\(((?:19|20)\d\d)\)\s*$", info.get("title") or "")
        if ty:      # ARD marks repeated episode titles of a series like that
            msg = (f"note: {info.get('title')!r} ({url}): title ends in ({ty.group(1)}), "
                   f"probably a series episode (series not recognized)")
            if notes is not None:
                notes.append(msg)
            elif DEBUG:
                print(msg, file=sys.stderr)
        year, src = production_year_src(info, url, getattr(a, "state", None),
                                        fetch=not getattr(a, "offline", False))
        if DEBUG and url not in YEAR_DEBUGGED:
            YEAR_DEBUGGED.add(url)
            print(f"debug: {stem} - " + (f"year {year} from {src}" if year else f"no year found ({src})"),
                  file=sys.stderr)
        if year and not re.search(r"(?<!\d)" + year + r"\W*$", stem):
            return f"{stem}.{year}", [stem] + legacy
    return stem, legacy


def mediathek_stem(info, url, ep=None):
    """(file name from the Mediathek's title and numbers, [older names])"""
    title = info.get("title") or info.get("id") or "video"
    series, season, episode = ep or episode_info(info, url)
    legacy = [safe_name(title), file_name_v3(title)]
    if season is None or episode is None:
        return file_name(title), legacy
    prefix = (file_name(series) + "." if series else "") + f"S{season:02d}E{episode:02d}"
    ep_title = episode_title(title, series)
    old_t = title                       # naming of version 2
    if series and old_t.lower().startswith(series.lower() + " - "):
        old_t = old_t[len(series) + 3:]
    legacy.append(prefix + "." + file_name_v3(old_t))
    return prefix + ("." + file_name(ep_title) if ep_title else ""), legacy


INFO_FIELDS = "%(.{id,title,series,season_number,episode_number,webpage_url,description,timestamp})j"


def source_label(url):
    """where a video is hosted and, if different, whose it is: ARD, ZDF,
    ARTE, or e.g. ZDF/ARD for ARD content in the ZDF Mediathek (ZDF ids
    page-video-ard-..., page-video-artede-...; ARD URLs carry the partner,
    /video/<show>/<title>/<partner>/<id>)"""
    u = url or ""
    if "zdf.de/" in u:
        slug = u.rstrip("/").rsplit("/", 1)[-1]
        m = re.match(r"page-video-(ard|artede|arte|3sat|kika|phoenix)-", slug)
        return "ZDF/" + {"artede": "ARTE"}.get(m.group(1), m.group(1).upper()) if m else "ZDF"
    if "ardmediathek.de/" in u:
        m = re.search(r"/video/[^/]+/[^/]+/([^/]+)/[^/]+/?$", u)
        p = (m.group(1) if m else "").lower()
        if p in ("zdf", "arte", "3sat", "phoenix", "kika"):
            return "ARD/" + p.upper()
        return "ARD"
    if "arte.tv/" in u:
        return "ARTE"
    return "?"


def list_titles(urls, a=None):
    """print the file names list-download would create (no download)"""
    from concurrent.futures import ThreadPoolExecutor
    st = getattr(a, "state", None)

    def one(url):
        e = st.ep(url) if st and not getattr(a, "refresh", False) else None
        if e and e.get("file"):                 # known from .mttool.json
            return e["file"], (None if Path(e["file"]).exists() else
                               "seemingly deleted" if e.get("downloaded") else None)
        if e and e.get("meta"):                 # .nfo fields stored: no yt-dlp
            info = e["meta"]
        else:
            r = ytdlp_run(["yt-dlp", "--encoding", "utf-8", "--no-playlist", "--no-warnings",
                                "--print", INFO_FIELDS, url], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=300)
            if r.returncode or not r.stdout.strip():
                err = ytdlp_error(r.stderr) or f"rc {r.returncode}"
                return None, f"{url}: yt-dlp failed: {friendly_ytdlp(err)}"
            info = json.loads(r.stdout.strip().splitlines()[-1])
        notes = []
        stem, legacy = output_stem(info, url, a=a, notes=notes)
        name = stem + ".mkv"
        if Path(name).exists():
            note = "exists"
        elif any(Path(n + ".mkv").exists() for n in legacy):
            note = "exists under older name, would be renamed"
        else:
            note = None
        return name, (notes, note)

    failed = 0
    with ThreadPoolExecutor(max_workers=PARALLEL) as ex:      # yt-dlp extraction is the slow part
        for url, (name, note) in zip(urls, ex.map(one, urls)):
            if isinstance(note, tuple):         # notes of this video come before its name
                for msg in note[0]:
                    sys.stdout.flush()
                    print(msg, file=sys.stderr, flush=True)
                note = note[1]
            if name is None:
                failed += 1
                print(f"FAILED: {note}", file=sys.stderr)
                continue
            line = f"{source_label(url):8s} {name}"
            print(f"{line}\t{url}" if getattr(a, "url", False) else line, flush=True)
            if note:
                print(f"   ({note})", file=sys.stderr, flush=True)
    return 1 if failed else 0


# ---------------------------------------------------------------- epdata.xml
# Episode lists from Wikipedia (generated elsewhere) for series like Tatort or
# Polizeiruf 110. A video of such a series is named after its epdata.xml
# episode: F<number>.<title>.<SssEee> (numbering as TheTVDB has it).
EPDATA_FILE = "/usr/local/claude/etc/epdata.xml"
# series TheTVDB numbers 1, 2, 3 ... (n-th year with episodes) instead of by year
EPDATA_ORDINAL_SEASONS = {"polizeiruf110"}
# series whose episodes are at least this many minutes long: in ARD lists,
# shorter videos not found in epdata.xml are dropped silently (interviews,
# making-ofs ARD does not mark as extras), found ones get a warning
EPDATA_MIN_MINUTES = {"polizeiruf110": 42}
EPDATA_MONTHS = {"jan": 1, "feb": 2, "mär": 3, "mar": 3, "apr": 4, "mai": 5, "jun": 6,
                 "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dez": 12}
EPDATA_NUMWORDS = {"1": "ein", "2": "zwei", "3": "drei", "4": "vier", "5": "fuenf", "6": "sechs",
                   "7": "sieben", "8": "acht", "9": "neun", "10": "zehn", "11": "elf", "12": "zwoelf"}
EPDATA_VARIANT_RE = re.compile(r"\s*\((?:klarer? Sprache|leichte Sprache|einfache Sprache|Hörfassung|"
                               r"Audiodeskription|mit [^)]*Untertitel\w*|Originalversion|OmU)\)", re.I)
_epdata_cache = {}


def ep_key(s):
    """compare key: lower case letters and digits; & = und, 1 = ein(s) ..."""
    import unicodedata
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("&", " und "))
    s = s.encode("ascii", "ignore").decode()
    s = re.sub(r"\b(\d{1,2})\b", lambda m: EPDATA_NUMWORDS.get(m.group(1), m.group(1)), s)
    return re.sub(r"[^a-z0-9]", "", s)


def ep_date(s):
    """airdate "1970-11-29", or "24. März 2008 (Das Erste) 13. Jan. 2008 (SF)"
    (first date counts)"""
    m = re.match(r"\d{4}-\d\d-\d\d", s or "")
    if m:
        return m.group(0)
    m = re.search(r"(\d{1,2})\. *([A-Za-zä]{3})\S* +(\d{4})", s or "")
    if m and m.group(2).lower() in EPDATA_MONTHS:
        return "%s-%02d-%02d" % (m.group(3), EPDATA_MONTHS[m.group(2).lower()], int(m.group(1)))
    return ""


def ep_clean(s):
    """title as used in file names (as tconvert.py): spaces, - . : ? etc. -> _"""
    import unicodedata
    s = re.sub(r"[^\w,!'+&()°]", "_", unicodedata.normalize("NFC", s or ""))
    return re.sub(r"_+", "_", s).strip("_")


def epdata_load(path=None):
    """{series key: series dict} of epdata.xml; {} if missing. Each series:
    {"name": "Polizeiruf 110", "eps": [episode dicts]}; episode dicts get
    "F" (F0082a), "SE" (S1983E04, S00E04, ...), "date", "fulltitle"."""
    path = path or EPDATA_FILE
    if path in _epdata_cache:
        return _epdata_cache[path]
    try:
        raw = Path(path).read_bytes()
    except OSError as e:
        if path != EPDATA_FILE:
            print(f"warning: {e}", file=sys.stderr)
        _epdata_cache[path] = {}
        return {}
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")        # the file is Latin-1 as its header says
    root = ET.fromstring(re.sub(r"^\ufeff?\s*<\?xml.*?\?>", "", text, flags=re.S))
    series = {}
    for s in root:
        eps = [dict(x.attrib) for x in s]
        ep_number(eps, ep_key(s.tag) in EPDATA_ORDINAL_SEASONS)
        series[ep_key(s.tag)] = {"name": s.tag.replace("_", " "), "tag": s.tag, "eps": eps}
    _epdata_cache[path] = series
    return series


def ep_number(eps, ordinal=False):
    """F number and TheTVDB SssEee for each episode of a series:
    - id starting with a digit: F + at least 4 digits + its letters (184a)
    - other ids (u3, s2e168a): the number of the numbered episode aired last
      before it + a, b, c ... (u3 -> F0082a)
    - season/seasonepisode from epdata.xml if given; otherwise S<year>E<n-th
      numbered episode of that year by airdate> (ordinal: S<n-th year with
      episodes>); ids not starting with a digit: S00E<n-th of them by airdate>"""
    for e in eps:
        e["id"] = e.get("episode") or e.get("name") or ""
        e["date"] = ep_date(e.get("airdate"))
        part = (e.get("titlepart") or "").strip()
        e["fulltitle"] = (e.get("title") or "") + (
            (" Teil " + part if re.fullmatch(r"\d{1,2}", part) else " " + part) if part else "")
    numbered = [e for e in eps if re.match(r"\d", e["id"])]
    for e in numbered:
        m = re.match(r"(\d+)(.*)", e["id"])
        e["F"] = "F%04d%s" % (int(m.group(1)), re.sub(r"\W", "", m.group(2)).lower())
    used = {e["F"] for e in numbered}
    dated = sorted((e for e in numbered if e["date"]), key=lambda e: (e["date"], e["F"]))
    for e in sorted((e for e in eps if not re.match(r"\d", e["id"])), key=lambda e: e["date"] or "9999"):
        prior = [n for n in dated if e["date"] and n["date"] <= e["date"]]
        base = "F%04d" % int(re.match(r"\d+", prior[-1]["id"]).group()) if prior else "F0000"
        for c in "abcdefghijklmnopqrstuvwxyz":
            if base + c not in used:
                e["F"] = base + c
                used.add(e["F"])
                break
    years = sorted({e["date"][:4] for e in dated})
    count = {}
    for e in dated:
        if e.get("season", "").isdigit() and e.get("seasonepisode", "").isdigit():
            continue
        y = e["date"][:4]
        count[y] = count.get(y, 0) + 1
        e["SE"] = ("S%02dE%02d" % (years.index(y) + 1, count[y]) if ordinal else
                   "S%sE%02d" % (y, count[y]))
    for e in eps:
        if e.get("season", "").isdigit() and e.get("seasonepisode", "").isdigit():
            e["SE"] = "S%02dE%02d" % (int(e["season"]), int(e["seasonepisode"]))
    specials = sorted((e for e in eps if not re.match(r"\d", e["id"]) and e["date"] and "SE" not in e),
                      key=lambda e: e["date"])
    for i, e in enumerate(specials, 1):
        e["SE"] = "S00E%02d" % i


def epdata_series(names, path=None):
    """the epdata.xml series for the first of names (series name from the
    Mediathek, directory name ...) that has one, or None"""
    data = epdata_load(path)
    for n in names:
        if n:
            s = data.get(ep_key(n)) or data.get(ep_key(strip_dir_year(n)))
            if s:
                return s
    return None


def ep_base(title):
    """epdata title without a trailing "- Teil N" (that is the part)"""
    return re.sub(r"\s*-?\s*Teil\s*\d+\s*$", "", title or "")


def epdata_match(series, title, plot="", day=None):
    """(episode dict, how) of the epdata series for a Mediathek title, or
    (None, reason). Title may carry "Series: ", "(1)", "(1/2)", "(2023)",
    "(Hörfassung)" ...; ties are broken by part, year (title, plot "Fernsehfilm
    Deutschland 2006"), broadcast day and investigator names in the plot."""
    import difflib
    if EPDATA_VARIANT_RE.search(title or ""):
        return None, "another version (" + EPDATA_VARIANT_RE.search(title).group().strip(" ()") + ")"
    t = title or ""
    sn = re.escape(series["name"])
    # "Donna Leon - X", "Donna Leon (20) – X", "Donna Leon 82) – X", "X – Donna Leon"
    m = re.match(r"\s*" + sn + r"\s*(?:\(?(\d+)\)\s*)?[:\-–|]\s*", t, flags=re.I)
    num = None
    if m:
        num, t = m.group(1), t[m.end():]
    else:
        t = re.sub(r"\s*[:\-–|]\s*" + sn + r"\s*$", "", t, flags=re.I)
    part = year = None
    m = re.search(r"\s*(?:\((\d)(?:/\d)?\)|-?\s*Teil\s*(\d))\s*$", t)
    if m:
        part, t = m.group(1) or m.group(2), t[:m.start()]
    m = re.search(r"\s*\(((?:19|20)\d\d)\)\s*$", t)
    if m:
        year, t = m.group(1), t[:m.start()]
    idx = {}
    for e in series["eps"]:
        idx.setdefault(ep_key(ep_base(e.get("title"))), []).append(e)
    hits, how = idx.get(ep_key(t), []), "title"
    if not hits:
        # spelling variants only, not titles that merely contain an episode
        # title ("Making-of: Mörderische Dorfgemeinschaft")
        close = [c for c in difflib.get_close_matches(ep_key(t), list(idx), n=2, cutoff=0.85)
                 if abs(len(c) - len(ep_key(t))) <= 3]
        if len(close) == 1:
            hits, how = idx[close[0]], "similar title"
    plot = plot or ""
    py = re.search(r"(?:[Ff]ilm|Krimi)[^0-9\n]{0,30}((?:19|20)\d\d)", plot)

    def narrow(h, pred, what):
        nonlocal how
        h2 = [e for e in h if pred(e)]
        if len(h) > 1 and 0 < len(h2) < len(h):
            how += " + " + what
            return h2
        return h

    if num:
        hits = narrow(hits, lambda e: num in (str(e.get("episode")), str(e.get("name"))), "number")
    if part:
        hits = narrow(hits, lambda e: e.get("titlepart") == part or
                      re.search(r"Teil\s*%s\s*$" % part, e.get("title") or ""), "part")
    if year:
        hits = narrow(hits, lambda e: e["date"][:4] == year or e.get("titleyear") == year, "year")
    if py:
        hits = narrow(hits, lambda e: e["date"][:4] in (py.group(1), str(int(py.group(1)) + 1)),
                      "year in plot")
    if day:
        hits = narrow(hits, lambda e: e["date"] == day, "air date")
    hits = narrow(hits, lambda e: any(n in plot for n in re.findall(r"[A-ZÄÖÜ][a-zäöüß]{3,}",
                                                                    e.get("team") or "")), "team")
    if len(hits) == 1:
        return hits[0], how
    if hits:
        return None, "ambiguous: " + ", ".join(h["F"] for h in hits)
    return None, "no such title in epdata.xml"


def epdata_stem(e):
    """F1231.Nichts_als_die_Wahrheit_Teil_1.S2023E05"""
    return ".".join(x for x in (e["F"], ep_clean(e["fulltitle"]), e.get("SE")) if x)


def epdata_for(info, url, a=None, notes=None):
    """(series, episode) from epdata.xml for a yt-dlp info dict, or None.
    The series is the Mediathek's series name or the current directory's."""
    path = getattr(a, "epdata", None)
    s = epdata_series([info.get("series"), current_dir_name()], path)
    if not s:
        return None
    day = None
    if info.get("timestamp"):
        import datetime
        day = datetime.datetime.fromtimestamp(info["timestamp"]).strftime("%Y-%m-%d")
    e, how = epdata_match(s, info.get("title") or "", info.get("description") or "", day)
    if not e:
        msg = f"note: {s['name']}: {info.get('title')!r} ({url}): {how}; Mediathek name used"
        if notes is not None:
            notes.append(msg)
        else:
            print(msg, file=sys.stderr)
        return None
    return s, e


def ep_season_episode(e):
    m = re.match(r"S(\d+)E(\d+)", e.get("SE") or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def epdata_nfo(root, s, e):
    """turn a movie/episode .nfo element into an episodedetails one for the
    epdata episode, keeping everything it had (Mediathek title as
    originaltitle, Mediathek date as premiered)"""
    root.tag = "episodedetails"
    old_title = root.findtext("title")
    for tag in ("title", "showtitle", "season", "episode", "aired", "director", "credits"):
        for x in root.findall(tag):
            root.remove(x)
    if old_title and not root.findtext("originaltitle"):
        o = ET.Element("originaltitle")
        o.text = old_title
        root.insert(0, o)
    season, episode = ep_season_episode(e)
    new = []
    for tag, text in (("title", e["fulltitle"]), ("showtitle", s["name"]),
                      ("season", season), ("episode", episode), ("aired", e["date"])):
        if text not in (None, ""):
            x = ET.Element(tag)
            x.text = str(text)
            new.append(x)
    for i, x in enumerate(new):
        root.insert(i, x)
    sub_el(root, "director", e.get("director"))
    for au in re.split(r"\s*(?:,|\bund\b)\s*", e.get("author") or ""):
        sub_el(root, "credits", au.strip())
    if not any(u.get("type") == "epdata" for u in root.findall("uniqueid")):
        sub_el(root, "uniqueid", e["F"], type="epdata")
    return root


# ---------------------------------------------------------------- Kodi metadata
META_FIELDS = ("%(.{id,title,description,series,season_number,episode_number,timestamp,"
               "upload_date,release_date,duration,thumbnails,thumbnail,webpage_url,"
               "channel,extractor_key,age_limit,display_id})j")
STUDIO = {"zdf": "ZDF", "ardbetamediathek": "ARD", "ardmediathek": "ARD", "ard": "ARD",
          "artetv": "ARTE", "arte": "ARTE"}


class YtdlpError(RuntimeError):
    """yt-dlp failed (as opposed to mttool.py itself)"""


def friendly_ytdlp(msg):
    m = re.match(r"Unsupported URL:\s*(\S+)", msg or "")
    return f"URL not supported by yt-dlp ({m.group(1)})" if m else msg


def describe_error(e):
    """failure text that says who failed: yt-dlp, ffmpeg (or another
    program), or mttool.py itself"""
    if isinstance(e, YtdlpError):
        return f"yt-dlp failed: {friendly_ytdlp(str(e))}"
    if isinstance(e, subprocess.CalledProcessError):
        prog = Path(str((e.cmd or ["?"])[0])).name
        return f"{prog} failed (exit status {e.returncode}; its messages are above)"
    if isinstance(e, subprocess.TimeoutExpired):
        return f"{Path(str((e.cmd or ['?'])[0])).name} did not finish within {e.timeout:.0f} s"
    if isinstance(e, SystemExit):
        return f"mttool.py: {e}"
    if isinstance(e, (urllib.error.URLError, OSError)) and not isinstance(e, FileNotFoundError):
        return f"mttool.py: network/file error: {e}"
    return f"mttool.py error: {type(e).__name__}: {e}"


def ytdlp_error(stderr):
    """yt-dlp's last error line without "ERROR: [Extractor] <id>: " and
    "(caused by ...)", e.g. "Unable to download JSON metadata: HTTP Error 404:
    Not Found" ("" if none)"""
    lines = [l for l in (stderr or "").strip().splitlines() if l.strip()]
    if not lines:
        return ""
    t = re.sub(r"^ERROR:\s*(?:\[[^\]]*\]\s*(?:\S+:\s+)?)?", "", lines[-1].strip())
    return re.sub(r"\s*\(caused by .*\)\s*$", "", t) or lines[-1].strip()


def ytdlp_meta(url):
    r = ytdlp_run(["yt-dlp", "--encoding", "utf-8", "--no-playlist", "--no-warnings",
                        "--print", META_FIELDS, url], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    if r.returncode or not r.stdout.strip():
        raise YtdlpError(ytdlp_error(r.stderr) or f"exit status {r.returncode}")
    return json.loads(r.stdout.strip().splitlines()[-1])


LIST_TITLES = {}        # play URL -> title as the index page listed it


def url_name(url, st=None):
    """title of a video for messages: as listed on its index page, else the
    stored yt-dlp title; None if unknown"""
    e = (st.ep(url) if st else None) or {}
    return e.get("list_title") or LIST_TITLES.get(url) or (e.get("meta") or {}).get("title")


def with_name(url, st=None, name=None):
    """'title (URL)' for messages about a video ('name (URL)' if a name is
    given, e.g. its file); just the URL if no title is known"""
    n = name or url_name(url, st)
    return f"{n} ({url})" if n and url else n or url


META_KEYS = ("id", "title", "description", "series", "season_number", "episode_number",
             "timestamp", "upload_date", "release_date", "duration", "thumbnail",
             "webpage_url", "channel", "extractor_key", "age_limit", "display_id")


def meta_subset(info):
    """the yt-dlp fields .nfo files are made of (thumbnails trimmed)"""
    m = {k: info.get(k) for k in META_KEYS if info.get(k) is not None}
    m["thumbnails"] = [{k: t[k] for k in ("url", "width", "height", "id", "preference") if t.get(k) is not None}
                       for t in info.get("thumbnails") or [] if t.get("url")]
    return m


def store_meta(st, url, info):
    if st and info:
        st.set_ep(url, meta=meta_subset(info), meta_time=now_iso())


def cached_meta(url, st=None, refresh=False):
    """.nfo fields of url: from the state file if known, else yt-dlp (stored)"""
    e = st.ep(url) if st else None
    if e and e.get("meta") and not refresh:
        return e["meta"]
    info = ytdlp_meta(url)
    store_meta(st, url, info)
    return info


def avail_stale(e):
    """stored availability missing or from an older version"""
    v = (e or {}).get("avail_v") or 1
    return (not e or "avail" not in e or v < 2 or (v == 2 and not e["avail"]))


def cached_avail(url, st=None, refresh=False):
    """availability() of url, from the state file if known (stored)"""
    e = st.ep(url) if st else None
    if not avail_stale(e) and not refresh:
        return e["avail"]
    av = availability(url, (e or {}).get("added"))
    if av is None:                      # failed: keep what is stored
        return (e or {}).get("avail") or {}
    if st:
        st.set_ep(url, avail=av, avail_v=AVAIL_VERSION)
    return av


def http_get_bytes(url, tries=4, what=None):
    """download url; retries truncated transfers (IncompleteRead), timeouts
    and server errors, but not 4xx. what: name for the warnings (file)"""
    import http.client
    import time
    for n in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            throttle(url, "http (image)")
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                want = r.headers.get("Content-Length")
                if want and want.isdigit() and len(data) < int(want):
                    raise http.client.IncompleteRead(data, int(want) - len(data))
                return data
        except urllib.error.HTTPError as e:
            if e.code < 500 or n == tries:
                raise
            err = e
        except (http.client.HTTPException, urllib.error.URLError, OSError) as e:
            if n == tries:
                raise
            err = e
        print(f"warning: {what or url}: {err}; retrying ({n}/{tries - 1})", file=sys.stderr)
        time.sleep(2 * n)


def pick_images(info):
    """(16:9 landscape URL, portrait-ish URL) - the largest of each shape"""
    land, port = None, None
    for t in info.get("thumbnails") or []:
        w, h = num(t.get("width")), num(t.get("height"))
        m = re.search(r"layout=(\d+)x(\d+)", t.get("url") or "")
        if not (w and h) and m:
            w, h = int(m.group(1)), int(m.group(2))
        if not (w and h):
            continue
        if 1.6 <= w / h <= 1.9 and (land is None or w * h > land[0]):
            land = (w * h, t["url"])
        elif w / h < 1.2 and (port is None or w * h > port[0]):
            port = (w * h, t["url"])
    land = land[1] if land else info.get("thumbnail")
    return land, (port[1] if port else None)


def save_image(url, base):
    """download url to base + .jpg/.png (webp etc. converted to jpg by ffmpeg)"""
    data = http_get_bytes(url, what=Path(str(base)).name + " (image)")
    if data[:3] == b"\xff\xd8\xff":
        path = Path(str(base) + ".jpg")
        path.write_bytes(data)
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        path = Path(str(base) + ".png")
        path.write_bytes(data)
    else:
        tmp = Path(str(base) + ".download")
        tmp.write_bytes(data)
        path = Path(str(base) + ".jpg")
        try:
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp),
                            str(path)], check=True)
        finally:
            tmp.unlink(missing_ok=True)
    return path


def write_xml(path, root):
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="UTF-8", xml_declaration=True)


def sub_el(parent, tag, text, **attrs):
    if text not in (None, ""):
        e = ET.SubElement(parent, tag, attrs)
        e.text = str(text)
        return e


def urls_from_nfo(path):
    """the <mediathekurl> values of a .nfo file (several for multi-episode
    files); exits with an error if there is none"""
    import html as htmlmod
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        sys.exit(f"error: {path}: {e}")
    urls = list(dict.fromkeys(htmlmod.unescape(u).strip()
                              for u in re.findall(r"<mediathekurl>\s*([^<]*?)\s*</mediathekurl>", text)))
    urls = [u for u in urls if u]
    if not urls:
        sys.exit(f"error: {path} has no <mediathekurl> (older .nfo? run download-metadata "
                 f"or list-download-metadata to add it)")
    print(f"{path}: {' '.join(urls)}", file=sys.stderr)
    return urls


AVAIL_TAGS = ("mediathekfrom", "mediathekbroadcast", "mediathekloginonlyuntil", "mediathekuntil")
AVAIL_VERSION = 3       # stored "avail" of older versions is fetched again
                        # (version 2: only if empty, it may be a failed fetch)


def local_to_utc_iso(t):
    """state time (server local, no zone) -> ISO UTC "...Z" """
    import datetime
    try:
        d = datetime.datetime.fromisoformat(t)
    except (TypeError, ValueError):
        return None
    if d.tzinfo is None:
        d = d.astimezone()
    return d.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def availability(url, added=None):
    """{"mediathekfrom": since when the video is online, "mediathekuntil":
    until when, "mediathekbroadcast": ARD, the TV broadcast this Mediathek
    release belongs to, "mediathekloginonlyuntil": ARD, before that only for
    signed-in users} as ISO times, as far as the Mediathek says; {} if not.
    ARD does not say since when a video is online (its other date is an
    older broadcast): mediathekfrom is "added", when a listing of this
    script first saw it (state time, given as added)."""
    def iso(v):
        return v.strip() if isinstance(v, str) and re.match(r"\d{4}-\d\d-\d\dT", v.strip()) else None
    out = {}
    try:
        if "ardmediathek.de/" in url:
            w = (json.loads(http_get(f"{ARD_API}/pages/ard/item/{video_key(url)}?embedded=true"))
                 .get("widgets") or [{}])[0]
            meta = ((w.get("mediaCollection") or {}).get("embedded") or {}).get("meta") or {}
            out = {"mediathekfrom": local_to_utc_iso(added) if added else None,
                   "mediathekbroadcast": iso(w.get("broadcastedOn")),
                   "mediathekloginonlyuntil": iso(w.get("loginOnlyUntil")),
                   "mediathekuntil": iso(w.get("availableTo") or meta.get("availableToDateTime"))}
        elif ARTE_PID_RE.search(url):
            lm = re.search(r"arte\.tv/(\w\w)/", url)
            rights = (json.loads(http_get(ARTE_CONFIG.format(
                lang=lm.group(1) if lm else "de", pid=ARTE_PID_RE.search(url).group(1))))
                ["data"]["attributes"].get("rights") or {})
            out = {"mediathekfrom": iso(rights.get("begin")), "mediathekuntil": iso(rights.get("end"))}
        elif "zdf.de/" in url:          # the page's schema.org VideoObject
            h = re.sub(r'\\+"', '"', http_get(url))
            f = re.search(r'"uploadDate"\s*:\s*"([^"]+)"', h) or re.search(r'"editorialDate"\s*:\s*"([^"]+)"', h)
            u = re.search(r'"expires"\s*:\s*"([^"]+)"', h) or re.search(r'"endDate"\s*:\s*"([^"]+)"', h)
            out = {"mediathekfrom": iso(f.group(1)) if f else None,
                   "mediathekuntil": iso(u.group(1)) if u else None}
    except Exception as e:
        print(f"warning: no availability dates for {with_name(url)}: {e}", file=sys.stderr)
        return None                     # not stored: tried again next time
    return {k: v for k, v in out.items() if v}


def nfo_add_url(nfo, url, st=None):
    """add <mediathekurl> and the availability dates (availability()) to an
    existing .nfo that lacks them (in place, the rest of the file
    untouched); several root blocks: skipped"""
    try:
        text = Path(nfo).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    add = {}
    if "<mediathekurl>" not in text:
        add["mediathekurl"] = url
    if "<year>" not in text and st and (st.ep(url) or {}).get("meta"):
        y = production_year(st.ep(url)["meta"], url, st)
        if y:
            add["year"] = y
    if len(re.findall(r"</(movie|episodedetails|tvshow)>", text)) != 1:
        return False
    cur = cached_avail(url, st)
    old = dict(re.findall(r"<(%s)>([^<]*)</\1>" % "|".join(AVAIL_TAGS), text))
    if cur and any(old.get(t) != cur.get(t) for t in AVAIL_TAGS):
        text = re.sub(r"^[ \t]*<(%s)>[^<]*</\1>[ \t]*\n?" % "|".join(AVAIL_TAGS), "", text, flags=re.M)
        add.update(cur)
    if not add:
        return False
    m = list(re.finditer(r"</(movie|episodedetails|tvshow)>", text))
    from xml.sax.saxutils import escape
    head = text[:m[0].start()]
    indent = "  " if head.endswith("\n") or head.rstrip(" ").endswith("\n") else ""
    lines = "".join(f"{indent}<{k}>{escape(v)}</{k}>\n" for k, v in add.items())
    new = head.rstrip(" ") + lines + text[m[0].start():]
    Path(nfo).write_text(new, encoding="utf-8")
    print(f"updated: {', '.join('<' + k + '>' for k in add)} in {nfo}", file=sys.stderr)
    return True


def write_metadata(url, a, dest_dir=Path(".")):
    """write Kodi .nfo + images for one video next to where download puts the MKV:
    episodes: <name>.nfo (episodedetails) + <name>-thumb.jpg, and in the folder
    tvshow.nfo / poster / fanart if missing; movies: <name>.nfo (movie) +
    <name>-poster / <name>-fanart"""
    st = getattr(a, "state", None)
    info = cached_meta(url, st, getattr(a, "refresh", False) or getattr(a, "force", False))
    series, season, episode = episode_info(info, url)
    epd = epdata_for(info, url, a) if not getattr(a, "no_epdata", False) else None
    if epd:
        stem = epdata_stem(epd[1])
        series = epd[0]["name"]
        season, episode = ep_season_episode(epd[1])
    else:
        stem, _ = mediathek_stem(info, url, (series, season, episode))
    stem = resolve_stem(getattr(a, "state", None), url, stem, info.get("id"), a, dest_dir)
    nfo = dest_dir / (stem + ".nfo")
    title = info.get("title") or stem
    studio = info.get("channel") or STUDIO.get((info.get("extractor_key") or "").lower())
    land, port = pick_images(info)
    is_episode = bool(epd) or (season is not None and episode is not None)
    result = {"series": series, "studio": studio, "land": land, "port": port,
              "is_episode": is_episode, "url": info.get("webpage_url") or url,
              "nfo": nfo.name, "file": stem + ".mkv", "written": False}
    if nfo.exists() and not a.force:
        if not a.dry_run:
            nfo_add_url(nfo, url, st)
        print(f"skip: {nfo} already exists (--force overwrites)", file=sys.stderr)
        return result
    day = None
    if info.get("timestamp"):
        import datetime
        day = datetime.datetime.fromtimestamp(info["timestamp"]).strftime("%Y-%m-%d")
    elif info.get("release_date") or info.get("upload_date"):
        d = info.get("release_date") or info.get("upload_date")
        day = f"{d[0:4]}-{d[4:6]}-{d[6:8]}"
    runtime = round(info["duration"] / 60) if info.get("duration") else None
    mpaa = f"FSK {info['age_limit']}" if info.get("age_limit") is not None else None
    if a.dry_run:
        kind = (f"episode {epd[1].get('SE') or 'without number'}" if epd else
                f"episode S{season:02d}E{episode:02d}" if is_episode else "movie")
        print(f"{nfo}  ({kind}; images: {'16:9' if land else '-'}, {'portrait' if port else '-'})")
        return result

    root = ET.Element("episodedetails" if is_episode else "movie")
    sub_el(root, "title", (episode_title(title, series) or title) if is_episode else title)
    sub_el(root, "year", production_year(info, url, st))
    if is_episode:
        sub_el(root, "showtitle", series)
        sub_el(root, "season", season)
        sub_el(root, "episode", episode)
    sub_el(root, "plot", info.get("description"))
    sub_el(root, "runtime", runtime)
    sub_el(root, "mpaa", mpaa)
    sub_el(root, "aired" if is_episode else "premiered", day)
    sub_el(root, "studio", studio)
    sub_el(root, "uniqueid", info.get("id"), type=(studio or "mediathek").lower(), default="true")
    sub_el(root, "mediathekurl", url)
    for k, v in cached_avail(url, st, getattr(a, "refresh", False) or getattr(a, "force", False)).items():
        sub_el(root, k, v)
    if epd:
        sub_el(root, "premiered", day)
        epdata_nfo(root, epd[0], epd[1])
    # images first: if one fails (after retries) nothing is written, the
    # episode counts as failed and the next run tries again; a permanently
    # missing image (HTTP 4xx) is only a warning
    if is_episode:
        images = [(land or port, "-thumb")] if land or port else []
    else:
        images = [(u, sfx) for u, sfx in ((port, "-poster"), (land, "-fanart")) if u]
    made = []
    for u, sfx in images:
        try:
            made.append(save_image(u, dest_dir / (stem + sfx)))
        except urllib.error.HTTPError as e:
            if e.code >= 500:
                raise_images(made, url, e)
            print(f"warning: image {u}: {e} (skipped)", file=sys.stderr)
        except Exception as e:
            raise_images(made, url, e)
    write_xml(nfo, root)
    print("wrote: " + ", ".join([nfo.name] + [m.name for m in made]))
    result["written"] = True
    return result


def raise_images(made, url, e):
    """remove the images written so far for this video and fail it"""
    for m in made:
        m.unlink(missing_ok=True)
    raise RuntimeError(f"image download failed for {url}: {e}; nothing written, "
                       f"try again later")


def meta_tag(html, name):
    import html as htmlmod
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]*content="([^"]*)"' % re.escape(name), html) or \
        re.search(r'<meta[^>]+content="([^"]*)"[^>]*(?:property|name)="%s"' % re.escape(name), html)
    return htmlmod.unescape(m.group(1)).strip() if m else None


def series_url_for(url):
    """series/collection page for an episode URL (ZDF, ARD, ARTE), or None"""
    m = re.search(r"zdf\.de/(?:play|video)/serien/([a-z0-9-]+)/", url)
    if m:
        return f"{ZDF}/serien/{m.group(1)}"
    if "ardmediathek.de/" in url:
        vm = ARD_VIDEO_RE.search(url)
        html = http_get(url)
        for sm in ARD_SEASON_RE.finditer(html):
            if not vm or sm.group(1) == vm.group(1):
                return ARD + sm.group(0)
        return None
    pm = ARTE_PID_RE.search(url)
    lm = re.search(r"arte\.tv/(\w\w)/", url)
    if pm and lm:
        html = http_get(url)
        for rc in dict.fromkeys(re.findall(r"RC-\d{6}", html)):
            try:
                if any(p == pm.group(1) for p, _, _ in arte_playlist(lm.group(1), rc)[1]):
                    return f"https://www.arte.tv/{lm.group(1)}/videos/{rc}/"
            except Exception:
                pass
    return None


def series_info(url):
    """{"title", "plot", "fanart", "poster"} of a ZDF/ARD/ARTE series page"""
    from urllib.parse import urlsplit, parse_qs, urlencode, urlunsplit
    html = http_get(url)
    plots = [p for p in (meta_tag(html, "description"), meta_tag(html, "og:description")) if p]
    info = {"title": meta_tag(html, "og:title"), "plot": max(plots, key=len) if plots else None,
            "fanart": meta_tag(html, "og:image"), "poster": None}
    og = info["fanart"] or ""
    if "zdf.de/" in url:
        m = re.search(r"/assets/([a-z0-9-]+)~\d+x\d+", og)
        if m:
            name = m.group(1)
            sizes = {(int(w), int(h)) for w, h in re.findall(re.escape(name) + r"~(\d+)x(\d+)", html)}
            wide = [s for s in sizes if 1.6 <= s[0] / s[1] <= 1.9]
            if wide:
                w, h = max(wide)
                info["fanart"] = f"{ZDF}/assets/{name}~{w}x{h}"
            for w, h in [(1152, 1296)] + sorted((s for s in sizes if s[0] / s[1] < 1.2), reverse=True):
                try:
                    u = f"{ZDF}/assets/{name}~{w}x{h}"
                    req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": UA})
                    throttle(u, "http HEAD")
                    urllib.request.urlopen(req, timeout=30).close()
                    info["poster"] = u
                    break
                except Exception:
                    continue
    elif "ardmediathek.de/" in url and og:
        inner = parse_qs(urlsplit(og).query).get("url")       # /img?imwidth=..&url=<image service>
        if inner:
            u = urlsplit(inner[0])
            q = parse_qs(u.query)
            q["w"] = ["1920"]
            info["fanart"] = urlunsplit(u._replace(query=urlencode(q, doseq=True)))
    elif ARTE_RC_RE.search(url):
        lang, rc = ARTE_RC_RE.search(url).groups()
        try:
            a = json.loads(http_get(ARTE_PLAYLIST.format(lang=lang, rc=rc)))["data"]["attributes"]["metadata"]
            info["title"] = a.get("title") or info["title"]
            info["plot"] = (a.get("description") or "").strip() or info["plot"]
        except Exception:
            pass
    if info["title"]:
        info["title"] = re.split(r"\s+-\s+(?:Staffel\s+\d+|.*jetzt streamen)", info["title"])[0].strip()
    return info


def write_series(r, a, series_url, dest_dir=Path(".")):
    """tvshow.nfo, fanart.*, poster.* in the folder: written if missing, with
    --force, or when tvshow.nfo is an older one of ours without <plot>"""
    tv = dest_dir / "tvshow.nfo"
    outdated = False
    if tv.exists():
        try:
            root = ET.parse(tv).getroot()
            outdated = root.find("plot") is None and root.find("studio") is not None
        except ET.ParseError:
            pass
    renew = a.force or outdated
    si = {}
    if series_url:
        try:
            si = series_info(series_url)
        except Exception as e:
            print(f"warning: no series info from {series_url}: {e}", file=sys.stderr)
    title = r["series"] or si.get("title")
    fanart = si.get("fanart") or r["land"]
    poster = si.get("poster") or r["port"]
    if a.dry_run:
        print(f"{tv}  (series {title!r}; plot: {'yes' if si.get('plot') else '-'}; "
              f"fanart: {'series' if si.get('fanart') else 'episode' if fanart else '-'}; "
              f"poster: {'series' if si.get('poster') else 'episode' if poster else '-'})")
        return
    made = []
    new_tv = False
    if not tv.exists() or renew:
        new_tv = not tv.exists()
        t = ET.Element("tvshow")
        sub_el(t, "title", title)
        sub_el(t, "plot", si.get("plot"))
        sub_el(t, "studio", r["studio"])
        write_xml(tv, t)
        made.append(tv.name)
    try:
        for url, base in ((fanart, "fanart"), (poster, "poster")):
            old = list(dest_dir.glob(base + ".*"))
            if url and (not old or renew):
                for o in old:
                    o.unlink()
                made.append(save_image(url, dest_dir / base).name)
    except Exception as e:
        if new_tv:                      # no tvshow.nfo: the next run does the series again
            tv.unlink(missing_ok=True)
            made.remove(tv.name)
        if made:
            print("wrote: " + ", ".join(made))
        raise RuntimeError(f"series image download failed: {e}")
    if made:
        print("wrote: " + ", ".join(made))


def metadata_many(urls, a, series_url=None):
    failed = []
    series_done = False
    st = getattr(a, "state", None)
    urls = not_ignored(urls, st)
    shared = shared_files(st) if st else set()
    import collections
    shared_nfos = {f for f, c in collections.Counter(
        e.get("nfo") for e in (st.data["episodes"].values() if st else []) if e.get("nfo")).items() if c > 1}
    quiet_skip_start(a)
    for n, url in enumerate(urls, 1):
        header(a, f"=== [{n}] {with_name(url, st)}")
        e = st.ep(url) if st and not getattr(a, "refresh", False) and not a.force else None
        if e and (e.get("file") in shared or plain_leftover(e) or
                  (e.get("base") and e.get("file") and Path(e["file"]).exists()
                   and e.get("nfo") and not Path(e["nfo"]).exists()
                   and Path(e["file"]).stem != Path(e["nfo"]).stem)):
            e = None
        if e and e.get("nfo"):                  # known from .mttool.json: no yt-dlp
            if Path(e["nfo"]).exists() and (not e.get("is_episode") or Path("tvshow.nfo").exists()):
                if not a.dry_run and e["nfo"] not in shared_nfos:
                    nfo_add_url(Path(e["nfo"]), url, st)
                print(f"skip: {e['nfo']} already exists", file=sys.stderr)
                continue
            if not Path(e["nfo"]).exists() and e.get("metadata"):
                print(f"warning: {e['nfo']} seemingly deleted (written {e['metadata']}), "
                      f"not writing again (--refresh to check)", file=sys.stderr)
                continue
        try:
            r = write_metadata(url, a)
            if st and r and not a.dry_run:
                e = st.ep(url) or {}
                st.set_ep(url, nfo=r["nfo"], is_episode=r["is_episode"], file=e.get("file") or r["file"],
                          metadata=now_iso() if r["written"] else (e.get("metadata") or
                                                                     (now_iso() if Path(r["nfo"]).exists() else None)))
                if r["written"]:
                    st.log("metadata", url=url, file=r["nfo"])
            if r and r["is_episode"] and not series_done:
                series_done = True
                su = getattr(a, "series_url", None) or series_url
                if not su:
                    try:
                        su = series_url_for(r["url"])
                    except Exception as e:
                        print(f"warning: series page not found: {e}", file=sys.stderr)
                write_series(r, a, su)
        except KeyboardInterrupt:
            raise
        except (Exception, SystemExit) as e:
            print(f"FAILED: {with_name(url, st)}: {describe_error(e)}", file=sys.stderr)
            failed.append(url)
        finally:
            if st and not a.dry_run:
                st.save()
    if isinstance(sys.stderr, QuietSkip):
        sys.stderr.end()
    quiet = quiet_skip_end()
    if len(urls) > 1:
        print(f"=== {len(urls) - len(failed)} ok, {len(failed)} failed"
              + (f" ({quiet} skipped quietly)" if quiet else ""), file=sys.stderr)
    return 1 if failed else 0


# ---------------------------------------------------------------- same name, other video
ID_SUFFIX_RE = re.compile(r"\.id[\w-]+$")


def id_suffix(vid):
    return ".id" + re.sub(r"[^\w-]+", "_", str(vid))


def ytdlp_id(url):
    """yt-dlp's id of a video (for older state entries without it)"""
    r = ytdlp_run(["yt-dlp", "--encoding", "utf-8", "--no-playlist", "--no-warnings",
                        "--print", "id", url], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    if r.returncode or not r.stdout.strip():
        raise RuntimeError(f"no yt-dlp id for {url}")
    return r.stdout.strip().splitlines()[-1]


def own_files(stem, dest_dir=Path(".")):
    """files of the download named stem: stem.mkv, stem.nfo, stem-thumb.jpg
    ...; not those of stem.id<id> or of a longer MKV name (Tatort.X.mkv is
    not part of Tatort.mkv)"""
    names = [p.name for p in dest_dir.iterdir() if p.is_file()]
    stems = {n[:-4] for n in names if n.endswith(".mkv")} | {stem}
    out = []
    for n in names:
        rest = n[len(stem):]
        if not n.startswith(stem) or rest[:1] not in (".", "-") or rest.startswith(".id"):
            continue
        best = max((x for x in stems if n.startswith(x) and n[len(x):len(x) + 1] in (".", "-")),
                   key=len)
        if best == stem:
            out.append(dest_dir / n)
    return out


def resolve_stem(st, url, stem, vid, a, dest_dir=Path(".")):
    """file name (without .mkv) for url when several videos get the same
    name stem: then every one of them is named stem.id<yt-dlp id>, and files
    already downloaded as plain stem are renamed to their own id. Records
    "id" and "base" (stem) of url in the state."""
    if st is None:
        return stem
    key = video_key(url)
    me = st.data["episodes"].get(key) or {}
    if vid and not a.dry_run:
        st.set_ep(url, id=str(vid), base=stem)
    group = {k: e for k, e in st.data["episodes"].items()
             if k != key and not e.get("ignored")
             and (e.get("base") == stem or e.get("file") == stem + ".mkv"
                  or (e.get("file") or "").startswith(stem + ".id"))}
    if not group:
        # alone (again): keep an id name it already has
        f = me.get("file") or ""
        return f[:-4] if f.startswith(stem + ".id") and (dest_dir / f).exists() else stem
    group[key] = me
    if getattr(a, "collided", None) is not None:    # these get their own .nfo/images after
        a.collided.update(e.get("url") for e in group.values() if e.get("url"))
        a.collided.add(url)
    # who owns the plain stem.* files: the url logged as downloading them
    # (under whatever name, followed through later renames), else the only
    # entry naming that file
    plain = stem + ".mkv"
    moved = {ev["old"]: ev["file"] for ev in st.data["log"]
             if ev.get("event") == "renamed" and ev.get("old") and ev.get("file")}

    def final(f):
        seen = set()
        while f in moved and f not in seen:
            seen.add(f)
            f = moved[f]
        return f

    owner = next((ev.get("url") for ev in reversed(st.data["log"])
                  if ev.get("event") == "downloaded" and ev.get("url") and ev.get("file")
                  and (ev["file"] == plain or final(ev["file"]) == plain)), None)
    owner_key = video_key(owner) if owner else None
    if owner_key not in group:
        claim = [k for k, e in group.items() if e.get("file") == plain]
        owner_key = claim[0] if len(claim) == 1 else None
    files = own_files(stem, dest_dir)
    if files:
        oe = (group[owner_key] if owner_key != key else me) if owner_key else {}
        oid = None
        if owner_key:
            try:
                oid = vid if owner_key == key else (oe.get("id") or ytdlp_id(oe["url"]))
            except Exception as ex:
                print(f"warning: {ex}", file=sys.stderr)
        # no plain name may stay: unknown owner -> .id-unknown; the owner's id
        # name exists already (downloaded again) -> .dup, for you to delete
        new = stem + (id_suffix(oid) if oid else ".id-unknown")
        for p in files:
            t = dest_dir / (new + p.name[len(stem):])
            if t.exists():
                t = dest_dir / (new + ".dup" + p.name[len(stem):])
            n = 1
            while t.exists():
                n += 1
                t = dest_dir / (new + f".dup{n}" + p.name[len(stem):])
            print(f"{'would rename' if a.dry_run else 'renamed'}: {p.name} -> {t.name}  "
                  f"(another video has the same name)", file=sys.stderr)
            if not a.dry_run:
                os.rename(p, t)
        if oid and owner_key and not a.dry_run:
            ou = oe.get("url") or url
            st.set_ep(ou, id=str(oid), base=stem, file=new + ".mkv",
                      nfo=(new + ".nfo") if (dest_dir / (new + ".nfo")).exists() else None)
            st.log("renamed", url=ou, file=new + ".mkv", old=plain, why="same name as another video")
    # other entries that only pointed to the plain file: it was never theirs
    if not a.dry_run:
        for k, e in group.items():
            if k not in (owner_key, key) and e.get("file") == plain:
                e.pop("file", None)
                e.pop("downloaded", None)
                e.pop("nfo", None)
                e.pop("metadata", None)
                st.dirty = True
    print(f"note: {plain}: {len(group)} videos get this name, each is named "
          f"{stem}.id<id>.mkv", file=sys.stderr)
    return stem + id_suffix(vid or key)


def plain_leftover(e):
    """an entry named <base>.id<id> while files named plain <base>.* exist"""
    b, f = e.get("base"), e.get("file") or ""
    return bool(b and f.startswith(b + ".id") and own_files(b))


def shared_files(st):
    """file names more than one state entry points to (only plain names)"""
    import collections
    c = collections.Counter(e.get("file") for e in st.data["episodes"].values() if e.get("file"))
    return {f for f, n in c.items() if n > 1}


# ---------------------------------------------------------------- download one
def download_one(url, a):
    """a: namespace with output, info_json, prefer_codec, keep, dry_run,
    state (State or None)"""
    st = getattr(a, "state", None) if url else None

    if a.output and Path(a.output).exists():
        print(f"skip: {a.output} already exists", file=sys.stderr)
        return 0
    dest_dir = Path(a.output).parent if a.output else Path(".")
    tmp_root = dest_dir / ".tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="mttool_", dir=tmp_root))
    try:
        info_path = work / "info.json"
        if a.info_json:
            shutil.copy(a.info_json, info_path)
        else:
            with open(info_path, "wb") as fh:
                run(["yt-dlp", "--encoding", "utf-8", "-J", "--no-playlist", url], stdout=fh)
        info = json.loads(info_path.read_text(encoding="utf-8"))
        if info.get("_type") == "playlist":
            sys.exit("URL is a playlist/index page; pass a single video URL")
        if getattr(a, "state", None) and not a.dry_run and not a.info_json:
            store_meta(a.state, url, info)
        formats = info.get("formats") or [info]

        p720 = getattr(a, "p720", False)
        video = pick_video(formats, a.prefer_codec or ("avc1" if p720 else "hevc"),
                           720 if p720 and not a.max_height else a.max_height,
                           1280 if p720 else None)
        tracks = pick_audio(formats, video)
        orig = next((t["lang"] for t in tracks if t["cls"] == 0), None)
        lang_order = [l for l in (orig, "deu") if l]
        for t in tracks:
            if t["lang"] not in lang_order:
                lang_order.append(t["lang"])
        subs = subtitle_plan(info, lang_order)

        title = info.get("title") or info.get("id") or "video"
        series, season, episode = episode_info(info, url)
        if a.output:
            out = Path(a.output)
        else:
            stem, legacy = output_stem(info, url, (series, season, episode), a)
            base = stem
            stem = resolve_stem(st, url, stem, info.get("id"), a, dest_dir)
            out = dest_dir / (stem + ".mkv")
            # older naming schemes: rename instead of downloading again
            for old in (dest_dir / (n + ".mkv") for n in (legacy if stem == base else [])):
                if not out.exists() and old != out and old.exists() and not a.dry_run:
                    os.rename(old, out)
                    print(f"renamed: {old} -> {out}", file=sys.stderr)
                    if st:
                        st.log("renamed", url=url, file=out.name, old=old.name)
        if out.exists():
            print(f"skip: {out} already exists", file=sys.stderr)
            if st and not a.dry_run:
                e = st.ep(url) or {}
                st.set_ep(url, file=out.name, downloaded=e.get("downloaded") or now_iso())
            return 0

        # ARD original version: a separate video whose audio becomes the first track
        ov_url = None
        if "ardmediathek.de/" in (info.get("webpage_url") or url or "") and not getattr(a, "no_ov", False):
            try:
                ov_url = ard_ov_url(info.get("webpage_url") or url)
            except Exception as e:
                print(f"warning: original version lookup failed: {e}", file=sys.stderr)
        ov_lang = getattr(a, "ov_lang", None) or "eng"

        print(f"title : {title}", file=sys.stderr)
        if season is not None and episode is not None:
            print(f"series: {series or '-'}  S{season:02d}E{episode:02d}", file=sys.stderr)
        print(f"video : {describe(video)}", file=sys.stderr)
        if ov_url:
            print(f"audio : [{ov_lang}] Originalversion  <- {ov_url} (audio only, --ov-lang, --no-ov)",
                  file=sys.stderr)
        for t in tracks:
            print(f"audio : [{t['lang']}] {t['note'] or '-'}  <- {t['fmt'].get('format_id')}", file=sys.stderr)
        for s in subs:
            src = "TTML" if s["ttml"] else ("VTT" if s["vtt"] else "SRT" if s["srt"] else "ASS")
            print(f"subs  : [{s['lang']}] {s['key']}{' SDH' if s['sdh'] else ''}{' forced' if s['forced'] else ''}"
                  f"  ASS from {src}, SRT", file=sys.stderr)
        print(f"output: {out}", file=sys.stderr)
        if a.dry_run:
            return 0

        # ---- download media through yt-dlp (re-using the extracted info)
        cache = {}

        def download(f, tag):
            fid = f["format_id"]
            if fid in cache:
                return cache[fid]
            run(["yt-dlp", "--load-info-json", str(info_path), "-f", fid, "-N", "8",
                 "--no-write-subs", "--no-mtime", "-o", str(work / f"{tag}.%(ext)s")])
            hits = [p for p in work.glob(f"{tag}.*") if not p.name.endswith((".part", ".ytdl"))]
            if len(hits) != 1:
                sys.exit(f"could not locate download for {fid}: {hits}")
            cache[fid] = hits[0]
            return hits[0]

        vpath = download(video, "video")
        apaths = [download(t["fmt"], f"audio{i}") for i, t in enumerate(tracks)]
        if ov_url:
            try:
                p = download_ov_audio(ov_url, info.get("duration"), work)
                tracks.insert(0, {"fmt": {}, "lang": ov_lang, "cls": 0,
                                  "note": f"{LANG_NAME.get(ov_lang, ov_lang)} (Originalversion)"})
                apaths.insert(0, p)
            except Exception as e:
                print(f"warning: original version not added: {e}", file=sys.stderr)

        # ---- subtitles (via yt-dlp: handles HLS subtitle playlists, headers, ...)
        def get_sub(key, ext, tag):
            run(["yt-dlp", "--load-info-json", str(info_path), "--skip-download",
                 "--write-subs", "--sub-langs", "^" + re.escape(key) + "$",
                 "--sub-format", ext, "-o", str(work / f"{tag}.%(ext)s")])
            hits = [p for p in work.glob(f"{tag}.*.{ext}")]
            if not hits or hits[0].stat().st_size == 0:
                raise RuntimeError(f"subtitle {key}.{ext} not downloaded")
            if hits[0].read_bytes()[:7] == b"#EXTM3U":
                raise RuntimeError(f"subtitle {key}.{ext} is an unresolved m3u8 playlist")
            return hits[0]

        def valid(p):
            return p is not None and p.exists() and p.stat().st_size > 0

        lang_count = {}
        for s in subs:
            lang_count[s["lang"]] = lang_count.get(s["lang"], 0) + 1
        sub_files = []  # (path, lang, title, sdh, forced)
        for i, s in enumerate(subs):
            name = LANG_NAME.get(s["lang"], s["lang"])
            label = name + (" SDH" if s["sdh"] else "") + (" forced" if s["forced"] else "")
            if lang_count[s["lang"]] > 1 and not (s["sdh"] or s["forced"]):
                label += f" [{s['names'] or s['key']}]"
            tag = f"sub{i}"
            ass = srt = None
            events, fontsize = [], 54
            # sources in order of preference: TTML (colours), VTT, SRT  -> own parser
            for kind in ("ttml", "vtt", "srt"):
                if events or not s[kind]:
                    continue
                try:
                    f = get_sub(s["key"], s[kind]["ext"], tag)
                    if kind == "ttml":
                        events, fontsize = ttml_to_events(f.read_bytes())
                    else:
                        events = vtt_to_events(f.read_text(encoding="utf-8", errors="replace"))
                    if not events:
                        print(f"warning: subtitle {s['key']}.{s[kind]['ext']}: no cues found", file=sys.stderr)
                except Exception as e:
                    print(f"warning: subtitle {s['key']}.{s[kind]['ext']}: {e}", file=sys.stderr)
            events = shift_events(events, info.get("duration"))
            if events:
                ass = work / f"{tag}.ass"
                ass.write_text(write_ass(events, f"{title} ({name})", fontsize), encoding="utf-8")
                srt = work / f"{tag}.srt"
                srt.write_text(write_srt(events), encoding="utf-8")
                print(f"subs  : {s['key']}: {len(events)} cues", file=sys.stderr)
            elif s["ass"]:          # only a native ASS is offered
                try:
                    ass = get_sub(s["key"], "ass", tag)
                    srt = ffmpeg_convert(ass, work / f"{tag}.srt")
                except Exception as e:
                    print(f"warning: subtitle {s['key']}.ass: {e}", file=sys.stderr)
            for p, kind in ((ass, "ASS"), (srt, "SRT")):
                if valid(p):
                    sub_files.append((p, s["lang"], f"{label} ({kind})", s["sdh"], s["forced"]))
                elif p is not None:
                    print(f"warning: subtitle {s['key']} {kind} is empty, skipped", file=sys.stderr)
            if ass is None and srt is None:
                print(f"warning: subtitle {s['key']} skipped", file=sys.stderr)

        # ---- mux
        inputs, maps, meta = [], [], []
        def add_input(p):
            if p in inputs:
                return inputs.index(p)
            inputs.append(p)
            return len(inputs) - 1

        maps += ["-map", f"{add_input(vpath)}:v:0"]
        for i, (t, p) in enumerate(zip(tracks, apaths)):
            maps += ["-map", f"{add_input(p)}:a:0"]
            disp = "default" if i == 0 else "0"
            if t["cls"] == 2:
                disp = "visual_impaired" if i else "default+visual_impaired"
            meta += [f"-metadata:s:a:{i}", f"language={t['lang']}",
                     f"-metadata:s:a:{i}", f"title={t['note'] or LANG_NAME.get(t['lang'], t['lang'])}",
                     f"-disposition:a:{i}", disp]
        # default subtitle: forced subs in the default audio language, else German
        # forced subs (ASS version only: players take the first default track)
        def_lang = tracks[0]["lang"] if tracks else None
        forced_ass = [p for p, lang, _, _, forced in sub_files if forced and p.suffix == ".ass"]
        def_sub = next((p for p, lang, _, _, forced in sub_files
                        if p in forced_ass and lang == def_lang), None) \
            or next((p for p, lang, _, _, forced in sub_files
                     if p in forced_ass and lang == "deu"), None)
        for i, (p, lang, stitle, sdh, forced) in enumerate(sub_files):
            maps += ["-map", f"{add_input(p)}:s:0"]
            is_def = p == def_sub
            disp = "+".join(x for x, on in (("default", is_def), ("hearing_impaired", sdh),
                                            ("forced", forced)) if on) or "0"
            meta += [f"-metadata:s:s:{i}", f"language={lang}",
                     f"-metadata:s:s:{i}", f"title={stitle}",
                     f"-disposition:s:{i}", disp]

        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y"]
        for p in inputs:
            cmd += ["-i", str(p)]
        tmp_out = work / out.name
        cmd += maps + ["-c", "copy", "-metadata", f"title={title}"] + meta + [str(tmp_out)]
        run(cmd)
        os.replace(tmp_out, out)   # same filesystem: .tmp lives in the output directory
        print(f"done: {out}", file=sys.stderr)
        if st:
            st.set_ep(url, file=out.name, downloaded=now_iso())
            st.log("downloaded", url=url, file=out.name)
        if hasattr(a, "new_downloads"):
            a.new_downloads.append(url)
        return 0
    finally:
        if a.keep:
            print(f"work dir kept: {work}", file=sys.stderr)
        else:
            shutil.rmtree(work, ignore_errors=True)
        try:
            tmp_root.rmdir()        # only succeeds if .tmp is empty
        except OSError:
            pass


def download_ov_audio(ov_url, duration, work):
    """download the smallest stream with audio of an ARD original version
    (all variants carry the same AAC track) into work/ov.*; checks that its
    duration matches the main video's"""
    ov_json = work / "ov.json"
    with open(ov_json, "wb") as fh:
        run(["yt-dlp", "--encoding", "utf-8", "-J", "--no-playlist", ov_url], stdout=fh)
    ov = json.loads(ov_json.read_text(encoding="utf-8"))
    od = ov.get("duration")
    if duration and od and abs(od - duration) > 2:
        raise RuntimeError(f"duration {od:.0f}s differs from {duration:.0f}s")
    fmts = [f for f in ov.get("formats") or [] if (f.get("acodec") or "none") != "none"]
    if not fmts:
        raise RuntimeError("no format with audio")
    f = min(fmts, key=lambda f: (f.get("protocol", "").startswith("m3u8") is False,
                                 num(f.get("height")) or 9999, num(f.get("tbr")) or 1e9))
    print(f"audio : original version <- {f.get('format_id')} ({describe(f)})", file=sys.stderr)
    run(["yt-dlp", "--load-info-json", str(ov_json), "-f", f["format_id"], "-N", "8",
         "--no-write-subs", "--no-mtime", "-o", str(work / "ov.%(ext)s")])
    hits = [p for p in work.glob("ov.*") if p.suffix not in (".json", ".part", ".ytdl")]
    if len(hits) != 1:
        raise RuntimeError(f"could not locate the download: {hits}")
    return hits[0]


# ---------------------------------------------------------------- mtvdl-convert
MTVDL_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ _]\d{2}_\d{2}(?:_\d{2})? ")
MTVDL_KM_RE = re.compile(r"\(\s*(\d+)\s*/\s*(\d+)\s*\)")                 # (1/6)
MTVDL_SE_RE = re.compile(r"\(?\bS(\d{1,3})\s*/?\s*E(\d{1,4})\b\)?", re.I)  # (S01/E09)
MTVDL_STAFFEL_RE = re.compile(r"\s*-?\s*\bStaffel\s+(\d+)\b", re.I)


def mtvdl_title_from_filename(stem):
    """'2024-06-06 19_40_00 Das Haus am Hang (1_6)' -> 'Das Haus am Hang (1/6)',
    'Diese Drombuschs-Der falsche Weg (S04_E04)-0927145264'
    -> 'Diese Drombuschs-Der falsche Weg (S04/E04)'"""
    t = MTVDL_PREFIX_RE.sub("", stem)
    t = re.sub(r"-\d{6,}$", "", t)                     # trailing MediathekView id
    t = re.sub(r"\((\d+)_(\d+)\)", r"(\1/\2)", t)
    return re.sub(r"\(S(\d+)_E(\d+)\)", r"(S\1/E\2)", t)


def loose(s):
    """compare key: lower case letters and digits only"""
    return re.sub(r"[\W_]+", "", (s or "").lower())


def split_dir_series(t, dir_name):
    """if t starts (loosely: case, blanks, '_', '-') with the directory name,
    return (series from the directory, rest of t), else None"""
    key = loose(dir_name)
    if not key:
        return None
    acc, i = "", 0
    while i < len(t) and len(acc) < len(key):
        acc += loose(t[i])
        i += 1
    if acc != key or (i < len(t) and t[i - 1].isalnum() and t[i].isalnum() and loose(t[i])):
        return None
    return re.sub(r"[_\s]+", " ", dir_name).strip(), t[i:].strip(" -–—:|·_")


def mtvdl_name(title, tagline=None, season=None, episode=None, dir_name=None):
    """(series, season, episode, episode title) from an mtv_dl title; the
    rules will grow with more series. Series name: the current directory if
    the title starts with it (loosely), else "Series - Episode", else
    tagline (MediathekView's "Thema") unless it looks like a category."""
    t = title or ""
    m = MTVDL_SE_RE.search(t)
    if m:
        season = season or int(m.group(1))
        episode = episode or int(m.group(2))
        t = MTVDL_SE_RE.sub(" ", t)
    m = MTVDL_KM_RE.search(t)
    if m:
        episode = episode or int(m.group(1))
        t = MTVDL_KM_RE.sub(" ", t)
    m = MTVDL_STAFFEL_RE.search(t)
    if m:
        season = season or int(m.group(1))
        t = MTVDL_STAFFEL_RE.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip(" -–—:|·")
    if episode is not None and season is None:
        season = 1
    series, ep_title = t, ""
    ds = split_dir_series(t, dir_name) if dir_name else None
    if ds:
        series, ep_title = ds
    elif " - " in t:
        series, ep_title = [x.strip() for x in t.split(" - ", 1)]
    elif tagline and " - " not in tagline and tagline.strip().lower() != t.lower():
        series, ep_title = tagline.strip(), t
    return series, season, episode, ep_title


def mtvdl_nfo(path):
    """fields of an mtv_dl (or any Kodi) .nfo"""
    root = ET.parse(path).getroot()
    f = {c.tag: (c.text or "").strip() for c in root}
    uid = root.find("uniqueid")
    f["uniqueid_type"] = uid.get("type") if uid is not None else None
    return f


DIR_YEAR_RE = re.compile(r"[\s._-]*[(\[]?(?:19|20)\d\d[)\]]?$")


def strip_dir_year(name):
    """'Ostfriesenkrimis.2017' -> 'Ostfriesenkrimis' (the year helps scrapers,
    but is not part of the series name); a name that is only a year stays"""
    return DIR_YEAR_RE.sub("", name) or name


def current_dir_name():
    """name of the current directory as the user sees it: $PWD (logical path,
    keeps the name of a symlink the shell went through) if it is the same
    directory, else the physical one"""
    pwd = os.environ.get("PWD")
    try:
        if pwd and os.path.samefile(pwd, "."):
            return Path(pwd).name
    except OSError:
        pass
    return Path.cwd().name


def mtvdl_convert(files, a):
    out_dir = Path(".out")
    failed = 0
    for arg in files:
        print(f"=== {arg}", file=sys.stderr)
        src = Path(arg)
        if src.name != arg or os.sep in arg or (os.altsep and os.altsep in arg):
            print(f"REJECTED: {arg}: only files in the current directory", file=sys.stderr)
            failed += 1
            continue
        if not src.is_file():
            print(f"FAILED: {arg}: no such file", file=sys.stderr)
            failed += 1
            continue
        stem = src.stem
        srt, nfo = Path(stem + ".srt"), Path(stem + ".nfo")
        meta = {}
        if nfo.is_file():
            try:
                meta = mtvdl_nfo(nfo)
            except ET.ParseError as e:
                print(f"warning: {nfo}: {e}", file=sys.stderr)
        else:
            print(f"warning: no {nfo}", file=sys.stderr)
        ttml = next((Path(stem + e) for e in (".xml", ".ttml") if Path(stem + e).is_file()), None)
        if not srt.is_file():
            srt = None
            if not ttml:
                print(f"warning: no {stem}.srt or {stem}.xml", file=sys.stderr)
        title = meta.get("title") or mtvdl_title_from_filename(stem)
        num = lambda k: int(meta[k]) if (meta.get(k) or "").isdigit() else None
        dir_name = strip_dir_year(current_dir_name())
        series, season, episode, ep_title = mtvdl_name(title, meta.get("tagline"),
                                                       num("season"), num("episode"), dir_name)
        if episode is None:            # try the file name too
            s2, season2, episode2, ep2 = mtvdl_name(mtvdl_title_from_filename(stem), meta.get("tagline"),
                                                    dir_name=dir_name)
            if episode2 is not None:
                series, season, episode, ep_title = s2, season2, episode2, ep2
        # running episode number without season: "Folge 739" in the title, or
        # a plot that starts with it -> S01E0739 (four digits)
        wide = False
        if episode is None:
            fm = re.search(r"\bFolge\s*[:.#-]?\s*(\d+)\b", title) or \
                re.match(r"\s*(?:(?:WH|Wdh|Wiederholung)\b[\s.:-]*)?Folge\s*[:.#-]?\s*(\d+)\b",
                         meta.get("plot") or "", re.I)
            if fm:
                episode = int(fm.group(1))
                explicit = num("season") or MTVDL_SE_RE.search(title) or MTVDL_STAFFEL_RE.search(title)
                season = season or 1
                wide = not explicit
                ep_title = episode_title(ep_title or "", series)
        if not split_dir_series(title, dir_name) and \
                not split_dir_series(mtvdl_title_from_filename(stem), dir_name) and \
                loose(series) != loose(dir_name):
            print(f"note: title does not start with the directory name {dir_name!r}", file=sys.stderr)
        # date of broadcast: .nfo <aired>, else the mtv_dl file name prefix
        dm = re.match(r"(\d{4}-\d{2}-\d{2})", meta.get("aired") or "") or re.match(r"(\d{4}-\d{2}-\d{2})", stem)
        aired_day = dm.group(1) if dm else None
        is_series = episode is not None or bool(series and ep_title)
        if episode is not None:
            out_stem = f"{file_name(series)}.S{season:02d}E{episode:0{4 if wide else 2}d}" + \
                (f".{file_name(ep_title)}" if ep_title else "")
        elif is_series:                # series known, number not: Series.YYYY-MM-DD.Title
            print(f"warning: no episode number in {title!r}, using the broadcast date", file=sys.stderr)
            out_stem = file_name(series) + (f".{aired_day}" if aired_day else "") + f".{file_name(ep_title)}"
        else:
            print(f"warning: no season/episode found in {title!r}", file=sys.stderr)
            out_stem = file_name(title)
        # ".conv" marks converted files: download & co. do not see them as present
        out_stem += ".conv"
        mkv, onfo = out_dir / (out_stem + ".mkv"), out_dir / (out_stem + ".nfo")
        ym = re.search(r"\((19\d\d|20\d\d)\)", meta.get("plot") or "") or \
            re.search(r"\b(?:Fernsehfilm|Spielfilm|Serie|Miniserie)\b[^.\n]{0,40}?\b(19\d\d|20\d\d)\b",
                      meta.get("plot") or "")
        year = ym.group(1) if ym else None
        subs_desc = [x.name for x in (ttml, srt) if x]
        print(f"{arg} -> {mkv}" + (f" (+{', '.join(subs_desc)})" if subs_desc else "")
              + (f", {onfo.name}" if nfo.is_file() else ""))
        if a.dry_run:
            continue
        if mkv.exists():
            print(f"skip: {mkv} already exists", file=sys.stderr)
            continue
        out_dir.mkdir(exist_ok=True)
        try:
            # audio streams without language -> deu
            pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a",
                                 "-show_entries", "stream_tags=language", "-of", "json", str(src)],
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
            streams = json.loads(pr.stdout or "{}").get("streams", [])
            # EBU-TT-D/TTML (.xml): coloured ASS, and the SRT too if none exists
            temps, ass_file, srt_from_ttml = [], None, None
            if ttml:
                try:
                    events, fontsize = ttml_to_events(ttml.read_bytes())
                    events = shift_events(events, media_duration(src))
                    if events:
                        ass_file = out_dir / ("." + out_stem + ".ass")
                        ass_file.write_text(write_ass(events, title, fontsize), encoding="utf-8")
                        temps.append(ass_file)
                        if not srt:
                            srt_from_ttml = out_dir / ("." + out_stem + ".srt")
                            srt_from_ttml.write_text(write_srt(events), encoding="utf-8")
                            temps.append(srt_from_ttml)
                    else:
                        print(f"warning: {ttml}: no cues", file=sys.stderr)
                except Exception as e:
                    print(f"warning: {ttml}: {e}", file=sys.stderr)
            srt_in = srt or srt_from_ttml
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-i", str(src)]
            subs = []                           # (input index, codec, title)
            if ass_file:
                cmd += ["-i", str(ass_file)]
                subs.append(("ass", "Deutsch (ASS)"))
            if srt_in:
                try:
                    srt_in.read_bytes().decode("utf-8")
                except UnicodeDecodeError:
                    cmd += ["-sub_charenc", "CP1252"]
                cmd += ["-i", str(srt_in)]
                subs.append(("srt", "Deutsch (SRT)"))
            cmd += ["-map", "0:v", "-map", "0:a"]
            for i in range(len(subs)):
                cmd += ["-map", f"{i + 1}:0"]
            cmd += ["-c:v", "copy", "-c:a", "copy"]
            for i, (codec, stitle) in enumerate(subs):
                cmd += [f"-c:s:{i}", "copy" if codec == "ass" else "srt",
                        f"-metadata:s:s:{i}", "language=deu", f"-metadata:s:s:{i}", f"title={stitle}",
                        f"-disposition:s:{i}", "0"]
            for i, st in enumerate(streams):
                if (st.get("tags") or {}).get("language", "und") in ("und", ""):
                    cmd += [f"-metadata:s:a:{i}", "language=deu"]
            cmd += ["-metadata", f"title={title}"]
            tmp = out_dir / ("." + out_stem + ".partial.mkv")
            try:
                run(cmd + [str(tmp)])
            finally:
                for t in temps:
                    t.unlink(missing_ok=True)
            os.replace(tmp, mkv)
            if nfo.is_file() or is_series:
                is_ep = is_series
                root = ET.Element("episodedetails" if is_ep else "movie")
                lost = [f"{k} {meta[k]}" for k in ("aired", "country") if meta.get(k)]
                if lost:                        # what Kodi has no field for (country = geo area)
                    root.append(ET.Comment(" mtv_dl: " + ", ".join(lost).replace("country", "geo") + " "))
                sub_el(root, "title", (ep_title or f"Folge {episode}") if is_ep else title)
                if is_ep:
                    sub_el(root, "showtitle", series)
                    sub_el(root, "season", season)
                    sub_el(root, "episode", episode)
                sub_el(root, "plot", meta.get("plot"))
                sub_el(root, "year", year)
                sub_el(root, "aired" if is_ep else "premiered", aired_day if is_ep else (meta.get("aired") or "")[:10] or None)
                sub_el(root, "studio", meta.get("studio"))
                sub_el(root, "uniqueid", meta.get("uniqueid"), type=meta.get("uniqueid_type") or "mtv_dl",
                       default="true")
                write_xml(onfo, root)
                if is_ep and series and not (out_dir / "tvshow.nfo").exists():
                    t = ET.Element("tvshow")
                    sub_el(t, "title", series)
                    tag = (meta.get("tagline") or "").strip()
                    if " - " in tag:            # MediathekView topic that is a category
                        sub_el(t, "genre", tag)
                    sub_el(t, "studio", meta.get("studio"))
                    write_xml(out_dir / "tvshow.nfo", t)
            print(f"done: {mkv}", file=sys.stderr)
        except Exception as e:
            print(f"FAILED: {arg}: {describe_error(e)}", file=sys.stderr)
            failed += 1
    return 1 if failed else 0


# ---------------------------------------------------------------- selfupdate
def epdata_rename(a):
    """rename downloads in the current directory (MKV and everything sharing
    its name: .nfo, -thumb.jpg, -poster ...) to the epdata.xml naming, using
    the title and plot of their .nfo (else the file name); .nfo files become
    Kodi episodes; .mttool.json follows"""
    s = epdata_series([getattr(a, "series", None), current_dir_name()], a.epdata)
    if not s:
        sys.exit(f"no epdata.xml series for {getattr(a, 'series', None) or current_dir_name()!r} "
                 f"in {a.epdata or EPDATA_FILE}")
    print(f"series: {s['name']}", file=sys.stderr)
    files = sorted(p.name for p in Path(".").iterdir() if p.is_file() and not p.name.startswith("."))
    stems = [f[:-4] for f in files if f.endswith(".mkv")]
    owner = {}                          # file -> longest MKV stem it starts with
    for f in files:
        best = max((st for st in stems if f.startswith(st) and f[len(st):len(st) + 1] in (".", "-")),
                   key=len, default=None)
        if best:
            owner.setdefault(best, []).append(f)
    st = State() if Path(STATE_FILE).exists() else None
    by_file = {}        # one file can belong to several URLs (ARD publishes some twice)
    if st:
        for k, e in st.data["episodes"].items():
            if e.get("file"):
                by_file.setdefault(e["file"], []).append(e)
    plan, taken, kept = [], set(files), []
    for stem in stems:
        if re.match(r"F\d{4}", stem):
            continue
        nfo = Path(stem + ".nfo")
        root = None
        title, plot = None, ""
        if nfo.exists():
            try:
                root = ET.parse(nfo).getroot()
                title, plot = root.findtext("title"), root.findtext("plot") or ""
            except ET.ParseError as e:
                print(f"warning: {nfo}: {e}", file=sys.stderr)
        if not title:
            title = stem.replace(".", " - ").replace("_", " ")
        e, how = epdata_match(s, title, plot)
        if not e:
            kept.append((stem + ".mkv", how))
            continue
        idm = ID_SUFFIX_RE.search(stem)
        new = epdata_stem(e) + (idm.group() if idm else "")
        moves = [(f, new + f[len(stem):]) for f in owner.get(stem, [])]
        clash = [t for _, t in moves if t in taken]
        if clash:
            kept.append((stem + ".mkv", f"{clash[0]} exists"))
            continue
        taken.update(t for _, t in moves)
        plan.append((stem, new, moves, root, e, how))
        print(f"rename: {stem}.mkv -> {new}.mkv" + (f"  ({how})" if how != "title" else ""))
    def report(head):
        print(head, file=sys.stderr)
        for f, why in kept:
            print(f"unchanged: {f}  ({why})", file=sys.stderr)

    fixed = repair_state(st, a.dry_run) if st else 0
    if a.dry_run:
        report(f"=== {len(plan)} to rename, {len(kept)} kept"
               + (f", {fixed} {STATE_FILE} entries to fix" if fixed else "") + " (dry run, nothing changed)")
        return 0
    import collections
    studios = collections.Counter()
    for stem, new, moves, root, e, how in plan:
        for f, t in moves:
            os.rename(f, t)
        if root is not None:
            studios[root.findtext("studio")] += 1
            write_xml(new + ".nfo", epdata_nfo(root, s, e))
        if st:
            for se in by_file.get(stem + ".mkv", []):
                se["file"] = new + ".mkv"
                if root is not None:
                    se["nfo"], se["is_episode"] = new + ".nfo", True
            st.log("renamed", file=new + ".mkv", old=stem + ".mkv", how="epdata " + how)
            st.dirty = True
    if plan and not Path("tvshow.nfo").exists():
        t = ET.Element("tvshow")            # no plot: the next metadata run renews it
        sub_el(t, "title", s["name"])
        sub_el(t, "studio", next((x for x, _ in studios.most_common() if x), "ARD"))
        write_xml("tvshow.nfo", t)
        print("wrote: tvshow.nfo", file=sys.stderr)
    if st:
        st.save()
    report(f"=== {len(plan)} renamed, {len(kept)} kept"
           + (f", {fixed} {STATE_FILE} entries fixed" if fixed else ""))
    return 0


def repair_state(st, dry_run=False):
    """entries of .mttool.json whose file is gone but was renamed
    (log "renamed" old -> file, followed in chains) get the current name;
    versions up to 36 updated only one of several URLs sharing a file"""
    moved = {}
    for ev in st.data["log"]:
        if ev.get("event") == "renamed" and ev.get("old") and ev.get("file"):
            moved[ev["old"]] = ev["file"]
    n = 0
    for e in st.data["episodes"].values():
        f = e.get("file")
        if not f or Path(f).exists() or f not in moved:
            continue
        new, seen = f, set()
        while new in moved and new not in seen:
            seen.add(new)
            new = moved[new]
        if not Path(new).exists():
            continue
        print(f"{'would fix' if dry_run else 'fixed'}: {STATE_FILE}: {f} -> {new}", file=sys.stderr)
        n += 1
        if not dry_run:
            e["file"] = new
            old_nfo = Path(f).stem + ".nfo"
            if e.get("nfo") == old_nfo and Path(Path(new).stem + ".nfo").exists():
                e["nfo"], e["is_episode"] = Path(new).stem + ".nfo", True
            st.dirty = True
    return n


def fix_subs(a):
    """MKVs (names from stdin, one per line) whose subtitle tracks start after
    the end of the video (broadcast time code 10:00:00, versions up to 45):
    move those tracks back by whole hours (-c copy, flags kept); the fixed
    copy replaces the file by an atomic rename. Prints OK / NEEDFIX (with
    --dry-run) / FIXED <file>; problems as ERROR <file>: ... on stderr."""
    import shutil

    def out(word, name, err=False):
        # names as raw bytes: UTF-8 and Latin-1 (Samba) names come out as they are
        stream = sys.stderr if err else sys.stdout
        stream.flush()
        stream.buffer.write(word.encode() + b" " + os.fsencode(name) + b"\n")
        stream.buffer.flush()

    def check(p):
        """(video duration, streams, {subtitle index: (offset, all cue starts)})"""
        vdur = media_duration(p, "v:0")
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "stream=index,codec_type,codec_name:stream_disposition", "-of", "json", str(p)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        streams = json.loads(r.stdout or "{}").get("streams", [])
        if not vdur or not streams:
            raise RuntimeError("cannot read it")
        need = {}
        for st in streams:
            if st.get("codec_type") != "subtitle":
                continue
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", str(st["index"]),
                                "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(p)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            starts = []
            for x in r.stdout.split():
                try:
                    starts.append(float(x.strip(",")))
                except ValueError:
                    pass
            if any(t > vdur + 60 for t in starts):
                need[st["index"]] = (hour_offset(starts, vdur), starts)
        return vdur, streams, need

    def fix(p, vdur, streams, need):
        """subtitle packets moved back by whole hours (setts), packets still
        outside the video dropped (noise=drop), everything copied"""
        tmp = p.with_name(".fixsubs." + p.name)
        keep = vdur          # cues starting after the video can never show
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               "-i", str(p), "-map", "0", "-c", "copy"]
        for i, (off, starts) in need.items():
            cmd += [f"-bsf:{i}", f"setts=ts=PTS-{off}/TB,noise=drop=lt(pts\\,-1/tb)+gt(pts*tb\\,{keep:.3f})"]
        for st in streams:                  # keep default/forced/... as they are
            flags = [k for k, v in (st.get("disposition") or {}).items() if v == 1]
            cmd += [f"-disposition:{st['index']}", "+".join(flags) or "0"]
        try:
            subprocess.run(cmd + [str(tmp)], check=True)
            d = media_duration(tmp)
            if not d or d > vdur + 120:     # the last cue may end a little after the video
                raise RuntimeError(f"result still {d}s long, original left alone")
            stt = p.stat()                  # keep owner and permissions
            shutil.copymode(p, tmp)
            try:
                os.chown(tmp, stt.st_uid, stt.st_gid)
            except OSError:
                pass
            os.replace(tmp, p)              # atomic: the original is never half written
        finally:
            tmp.unlink(missing_ok=True)

    rc = 0
    for line in sys.stdin.buffer:
        name = os.fsdecode(line.rstrip(b"\r\n"))
        if not name.strip():
            continue
        p = Path(name)
        try:
            vdur, streams, need = check(p)
            if not need:
                out("OK", name)
            elif a.dry_run:
                out("NEEDFIX", name)
            else:
                fix(p, vdur, streams, need)
                out("FIXED", name)
        except Exception as e:
            sys.stderr.flush()
            sys.stderr.buffer.write(b"ERROR " + os.fsencode(name) + b": " + str(e).encode() + b"\n")
            sys.stderr.buffer.flush()
            rc = 1
    return rc


def not_ignored(urls, st):
    """urls without those marked by the ignore command (silently)"""
    if not st:
        return urls
    return [u for u in urls if not (st.ep(u) or {}).get("ignored")]


def find_by_name(st, target, a=None):
    """state entries [(key, entry)] of a file name (with or without .mkv /
    .nfo / directory; also the name shared by several .id<id> videos, and
    the name a not yet downloaded video would get, as info shows it)"""
    name = re.sub(r"\.(mkv|nfo)$", "", Path(target).name)
    eps = list(st.data["episodes"].items()) if st else []
    hits = [(k, e) for k, e in eps if e.get("file") == name + ".mkv" or e.get("nfo") == name + ".nfo"]
    hits = hits or [(k, e) for k, e in eps if e.get("base") == name]
    if not hits:
        for k, e in eps:
            if e.get("file") or not e.get("meta"):
                continue
            try:
                if output_stem(e["meta"], e.get("url") or "", a=a, notes=[])[0] == name:
                    hits.append((k, e))
            except Exception:
                pass
    return hits


def resolve_targets(items, st, a=None):
    """URLs for download arguments: URLs as they are; anything else is a file
    name, looked up in the state file, else (.nfo, or NAME.nfo next to it)
    the <mediathekurl> of that .nfo. Unknown names: error message, skipped"""
    urls, bad = [], 0
    for x in items:
        if re.search(r"ardmediathek\.de/film/", x):
            # an ARD film page (not supported by yt-dlp): its video, without AD/DGS versions
            vids = index_play_urls(x)
            print(f"note: {x}: ARD film page, its video: {' '.join(vids) or 'none found'}",
                  file=sys.stderr)
            urls += vids
            bad += not vids
            continue
        if re.match(r"https?://", x):
            urls.append(x)
            continue
        hits = find_by_name(st, x, a)
        if hits:
            if len(hits) > 1:
                print(f"note: {x} is the name of {len(hits)} videos: using all of them", file=sys.stderr)
            urls += [e["url"] for _, e in hits if e.get("url")]
            continue
        nfo = Path(x) if x.lower().endswith(".nfo") else Path(re.sub(r"\.mkv$", "", x) + ".nfo")
        if nfo.exists() and "<mediathekurl>" in nfo.read_text(encoding="utf-8", errors="replace"):
            urls += urls_from_nfo(str(nfo))
            continue
        print(f"error: {x}: neither a URL nor a file name known in {STATE_FILE} "
              f"(nor a .nfo with <mediathekurl>)", file=sys.stderr)
        bad += 1
    if bad and not urls:
        sys.exit(1)
    return list(dict.fromkeys(urls))


def ignore(a):
    """mark a video (URL, or file name with/without .mkv) as never to be
    downloaded again: no download, no "seemingly deleted" warning. Its files,
    if present, are deleted after asking, else left alone untracked. If it
    was one of several videos with the same name (.id<id> files) and only
    one other is left, that one loses its .id part."""
    import shutil
    st = State()
    target = a.target
    if re.match(r"https?://", target):
        k = video_key(target)
        e = st.data["episodes"].get(k)
        if e is None:                       # never downloaded: ignore it in advance
            e = st.data["episodes"][k] = {"url": target}
        hits = [(k, e)]
    else:
        name = re.sub(r"\.(mkv|nfo)$", "", target)
        hits = find_by_name(st, target, a)
        if not hits:
            sys.exit(f"{name}: no video of that name in {STATE_FILE}")
        if len(hits) > 1:
            names = ", ".join(e.get("file") or e.get("url") for _, e in hits)
            sys.exit(f"{name} is the name of {len(hits)} videos ({names}): give the .id name or the URL")
    k, e = hits[0]
    if e.get("ignored"):
        print(f"already ignored: {e.get('url')}", file=sys.stderr)
        return 0
    stem = (e.get("file") or "")[:-4] or None
    files = own_files(stem) if stem else []
    if e.get("nfo") and Path(e["nfo"]).exists() and Path(e["nfo"]) not in files:
        files.append(Path(e["nfo"]))
    gone = True
    if files:
        for f in sorted(files):
            print(f"  {f.name}")
        try:
            ans = input(f"delete these {len(files)} file(s)? [y/N] ")
        except EOFError:
            ans = ""
        if ans.strip().lower() in ("y", "yes", "j", "ja"):
            for f in files:
                f.unlink()
            print(f"deleted {len(files)} file(s)", file=sys.stderr)
        else:
            gone = False
            print("files left alone (no longer tracked)", file=sys.stderr)
    base = e.get("base")
    for x in ("file", "nfo", "downloaded", "metadata", "is_episode"):
        e.pop(x, None)
    e["ignored"] = now_iso()
    st.log("ignored", url=e.get("url"), file=(stem + ".mkv") if stem else None)
    print(f"ignored: {e.get('url')}", file=sys.stderr)
    # the last other video of that name loses its .id ending
    if base and gone and stem and stem != base:
        others = [x for kk, x in st.data["episodes"].items()
                  if kk != k and not x.get("ignored")
                  and (x.get("base") == base or (x.get("file") or "").startswith(base + ".id"))]
        if len(others) == 1 and (others[0].get("file") or "").startswith(base + ".id") \
                and not own_files(base):
            o = others[0]
            ostem = o["file"][:-4]
            for f in own_files(ostem):
                t = Path(base + f.name[len(ostem):])
                if not t.exists():
                    os.rename(f, t)
                    print(f"renamed: {f.name} -> {t.name}  (the only copy left)", file=sys.stderr)
            o["file"] = base + ".mkv"
            if o.get("nfo", "").startswith(ostem):
                o["nfo"] = base + o["nfo"][len(ostem):]
            st.log("renamed", url=o.get("url"), file=base + ".mkv", old=ostem + ".mkv",
                   why="only copy left")
    st.dirty = True
    st.save()
    return 0


def purge(a):
    """delete all files of the download NAME (also its .id<id> and .dup
    variants: .mkv, .nfo, -thumb ...) and forget them in .mttool.json
    (log kept), so the next list-download(-all) gets them fresh"""
    name = re.sub(r"\.(mkv|nfo)$", "", a.name)
    names = [p.name for p in Path(".").iterdir() if p.is_file() and not p.name.startswith(".")]
    stems = {n[:-4] for n in names if n.endswith(".mkv")}

    def ours(stem):
        return stem == name or stem.startswith(name + ".id")

    files = []
    for n in names:
        if not (n.startswith(name) and n[len(name):len(name) + 1] in (".", "-")):
            continue
        owner = max((x for x in stems if n.startswith(x) and n[len(x):len(x) + 1] in (".", "-")),
                    key=len, default=None)
        if owner is None or ours(owner):
            files.append(n)
    st = State() if Path(STATE_FILE).exists() else None
    keys = []
    if st:
        for k, e in st.data["episodes"].items():
            f, nfo = e.get("file") or "", e.get("nfo") or ""
            if (e.get("base") == name or ours(f[:-4]) and f.endswith(".mkv")
                    or nfo.endswith(".nfo") and ours(nfo[:-4])):
                keys.append(k)
    if not files and not keys:
        print(f"nothing found for {name}", file=sys.stderr)
        return 1
    for n in sorted(files):
        print(f"{'would delete' if a.dry_run else 'delete'}: {n}")
    for k in keys:
        print(f"{'would forget' if a.dry_run else 'forget'}: {st.data['episodes'][k].get('url')}")
    if a.dry_run:
        return 0
    if not a.yes:
        try:
            ans = input(f"delete {len(files)} file(s) and forget {len(keys)} URL(s)? [y/N] ")
        except EOFError:
            ans = ""
        if ans.strip().lower() not in ("y", "yes", "j", "ja"):
            print("nothing changed", file=sys.stderr)
            return 1
    for n in files:
        os.unlink(n)
    if st:
        for k in keys:
            e = st.data["episodes"].pop(k)
            st.log("purged", url=e.get("url"), file=e.get("file"))
        st.dirty = True
        st.save()
    print(f"=== deleted {len(files)} file(s), forgot {len(keys)} URL(s); "
          f"list-download(-all) gets them again", file=sys.stderr)
    return 0


def selfupdate(assume_yes=False):
    """compare with the version on GitHub; after approval replace this file"""
    import urllib.error
    try:
        new = http_get(UPDATE_URL)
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
    me = Path(__file__).resolve()
    if not assume_yes:
        if not sys.stdin.isatty():
            print("selfupdate: no terminal to ask for approval; run with --yes", file=sys.stderr)
            return 1
        if input(f"Replace {me} with version {remote}? [y/N] ").strip().lower() not in ("y", "yes"):
            print("not updated")
            return 0
    backup = me.with_name(me.name + f".v{VERSION}")
    tmp = me.with_name("." + me.name + ".new")
    tmp.write_text(new, encoding="utf-8")
    os.chmod(tmp, os.stat(me).st_mode)
    shutil.copy2(me, backup)
    os.replace(tmp, me)                           # atomic on the same filesystem
    print(f"updated {me} to version {remote} (previous version kept as {backup.name})")
    return 0


# ---------------------------------------------------------------- main
class QuietSkip:
    """stderr for --quiet-skip: drops "skip: ..." lines and prints a video's
    "=== [n] URL" header only when anything else is written for it"""

    def __init__(self, real):
        self.real, self.header, self.swallow, self.skipped = real, None, False, 0

    def start(self, header):
        self.header, self.swallow = header, False

    def write(self, s):
        if self.swallow and s == "\n":
            self.swallow = False
            return len(s)
        self.swallow = False
        if s.startswith("skip:") and self.header is not None:
            self.swallow = True
            self.skipped += 1
            return len(s)
        if self.header is not None and s:
            h, self.header = self.header, None
            self.real.write(h)
        return self.real.write(s)

    def end(self):
        self.header = None

    def release(self):
        """something else is printed for this video: show its header first"""
        if self.header is not None:
            h, self.header = self.header, None
            self.real.write(h)
            self.real.flush()

    def __getattr__(self, name):
        return getattr(self.real, name)


class QuietSkipOut:
    """stdout for --quiet-skip: releases the held-back header first"""

    def __init__(self, real, err):
        self.real, self.err = real, err

    def write(self, s):
        if s:
            self.err.release()
        return self.real.write(s)

    def __getattr__(self, name):
        return getattr(self.real, name)


def header(a, text):
    """print the "=== [n] URL" line, or hold it back with --quiet-skip"""
    if isinstance(sys.stderr, QuietSkip):
        sys.stderr.start(text + "\n")
    else:
        print(text, file=sys.stderr)


def quiet_skip_start(a):
    if getattr(a, "quiet_skip", False) and not isinstance(sys.stderr, QuietSkip):
        sys.stderr = QuietSkip(sys.stderr)
        sys.stdout = QuietSkipOut(sys.stdout, sys.stderr)


def quiet_skip_end():
    if isinstance(sys.stderr, QuietSkip):
        q = sys.stderr
        sys.stderr = q.real
        if isinstance(sys.stdout, QuietSkipOut):
            sys.stdout = sys.stdout.real
        return q.skipped
    return 0


def download_many(urls, a):
    ok = 0
    failed = []
    st = getattr(a, "state", None)
    urls = not_ignored(urls, st)
    shared = shared_files(st) if st else set()
    if not hasattr(a, "collided"):
        a.collided = set()
    quiet_skip_start(a)
    for n, url in enumerate(urls, 1):
        header(a, f"=== [{n}] {with_name(url, st)}")
        e = st.ep(url) if st and not getattr(a, "refresh", False) and not a.output else None
        if e and (e.get("file") in shared or plain_leftover(e)):   # same name: sort out
            e = None
        if e and e.get("file"):                 # known from .mttool.json: no yt-dlp
            if Path(e["file"]).exists():
                print(f"skip: {e['file']} already exists", file=sys.stderr)
                ok += 1
                continue
            if e.get("downloaded"):
                print(f"warning: {e['file']} seemingly deleted (downloaded {e['downloaded']}), "
                      f"not downloading again (--refresh to check)", file=sys.stderr)
                ok += 1
                continue
        if a.dry_run and hasattr(a, "new_downloads"):
            a.new_downloads.append(url)         # list-download-all --dry-run: would be new
        try:
            download_one(url, a)
            ok += 1
        except KeyboardInterrupt:
            raise
        except (Exception, SystemExit) as e:
            print(f"FAILED: {with_name(url, st)}: {describe_error(e)}", file=sys.stderr)
            failed.append(url)
        finally:
            if st and not a.dry_run:
                st.save()
    if isinstance(sys.stderr, QuietSkip):
        sys.stderr.end()
    quiet = quiet_skip_end()
    print(f"=== {ok} ok, {len(failed)} failed" + (f" ({quiet} skipped quietly)" if quiet else ""),
          file=sys.stderr)
    same = [u for u in getattr(a, "collided", ()) if u]
    if same and not a.output:
        # videos sharing a name: each gets its .nfo/images under its id name,
        # to compare them
        print(f"=== metadata for {len(same)} video(s) sharing a name", file=sys.stderr)
        a.collided = None
        a.force = getattr(a, "force", False)
        metadata_many(same, a)
    for u in failed:
        print(f"failed: {u}", file=sys.stderr)
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(prog=Path(sys.argv[0]).name, description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    ap.add_argument("--debug", action="store_true",
                    help="log every request to a server (time, http or yt-dlp, URL); "
                         "may be given anywhere on the command line")
    sub = ap.add_subparsers(dest="cmd", metavar="{info,list,list-title,list-download,list-download-metadata,list-download-all,list-validate,download,download-all,download-metadata,mtvdl-convert,epdata-rename,ignore,purge,fix-subs,selfupdate}")

    def epdata_opts(p):
        p.add_argument("--epdata", metavar="FILE",
                       help=f"episode data of series like Tatort (default {EPDATA_FILE})")
        p.add_argument("--no-epdata", action="store_true", help="name files after the Mediathek only")

    def dl_opts(p):
        p.add_argument("--prefer-codec",
                       help="preferred video codec at equal resolution: hevc (default; avc1 "
                            "with --720p), avc1, av01, vp9 or a vcodec prefix")
        p.add_argument("--max-height", type=int, help="limit video resolution, e.g. 1080")
        p.add_argument("--720p", dest="p720", action="store_true",
                       help="at most 1280x720, H.264 preferred (for small players such as a "
                            "Raspberry Pi 1)")
        p.add_argument("--ov-lang",
                       help="ARD: language of the original version's audio (ISO 639-2, e.g. "
                            f"fra); remembered in {STATE_FILE}, default eng")
        p.add_argument("--no-ov", action="store_true",
                       help="ARD: do not add the original version's audio")
        p.add_argument("--refresh", action="store_true",
                       help=f"ignore what {STATE_FILE} knows, ask yt-dlp again")
        p.add_argument("--keep", action="store_true", help="keep the temporary work directory")
        p.add_argument("--quiet-skip", action="store_true",
                       help="no output for videos that are skipped because they exist")
        epdata_opts(p)
        p.add_argument("--dry-run", action="store_true", help="only print what would be done")

    def list_opts(p):
        p.add_argument("index_url", nargs="*",
                       help=f"series/collection page(s) of one series (default: the URLs "
                            f"in {FROM_FILE}, one per line)")
        p.add_argument("--trailers", action="store_true", help="include trailers")
        p.add_argument("--extras", action="store_true",
                       help="also keep extras (ZDF/ARD series: videos without episode number)")
        p.add_argument("--variants", action="store_true",
                       help="ARD: also list audio description / sign language versions")
    p = sub.add_parser("info", help=f"status of this directory's series ({FROM_FILE}): new, "
                                    "expiring, expired, untracked episodes")
    p.add_argument("--refresh", action="store_true",
                   help=f"list the {FROM_FILE} pages again, fetch data of new episodes")
    p.add_argument("--update", action="store_true", help='move "new" episodes to "current"')
    p.add_argument("--trailers", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--extras", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--variants", action="store_true", help=argparse.SUPPRESS)
    epdata_opts(p)
    p = sub.add_parser("list", help="print the play URLs of an ARD/ZDF/ARTE index page")
    list_opts(p)
    p = sub.add_parser("list-download", help="download all videos of an ARD/ZDF/ARTE index page")
    list_opts(p)
    dl_opts(p)
    p = sub.add_parser("list-title", help="print the file names list-download would create")
    list_opts(p)
    dl_opts(p)
    p.add_argument("--url", action="store_true", help="also print each video's URL (after a tab)")
    p = sub.add_parser("list-validate", help="check 'list' against stored expected results")
    p.add_argument("--print-current", action="store_true",
                   help="also print current results in VALIDATE format")
    p = sub.add_parser("mtvdl-convert", help="convert mtv_dl downloads (FILE.mp4 + .srt + .nfo) "
                                             "into .out/Series.SxxEyy.mkv + Kodi .nfo")
    p.add_argument("files", nargs="+", help="mtv_dl .mp4 files in the current directory")
    p.add_argument("--dry-run", action="store_true", help="only print what would be done")
    p = sub.add_parser("epdata-rename", help="rename downloads in this directory to the epdata.xml "
                                             "names F<nr>.<title>.<SssEee> (+ .nfo as episodes)")
    p.add_argument("--series", help="epdata.xml series (default: the directory name)")
    p.add_argument("--dry-run", action="store_true", help="only print what would be renamed")
    epdata_opts(p)
    p = sub.add_parser("fix-subs", help="MKV names from stdin: move subtitles that start hours "
                                        "after the video (ARD broadcast time code) back")
    p.add_argument("--dry-run", action="store_true", help="only report OK / NEEDFIX")
    p = sub.add_parser("ignore", help="never download URL (or file NAME) again; asks whether "
                                      "to delete its files")
    p.add_argument("target", metavar="URL|NAME", help="video URL, or file name (with or without .mkv)")
    p = sub.add_parser("purge", help="delete all files of a download NAME (.id/.dup variants, "
                                     ".nfo, images) and forget it, to download it fresh")
    p.add_argument("name", help="file name without .mkv, e.g. F0981.Fünf_Minuten_Himmel.S2016E13")
    p.add_argument("--dry-run", action="store_true", help="only list what would be deleted")
    p.add_argument("--yes", action="store_true", help="do not ask")
    p = sub.add_parser("selfupdate", help="update this script from GitHub (asks first)")
    p.add_argument("--yes", action="store_true", help="update without asking")
    def meta_opts(p):
        p.add_argument("--force", action="store_true",
                       help="overwrite existing .nfo files and series images")
        p.add_argument("--dry-run", action="store_true", help="only print what would be written")
        p.add_argument("--refresh", action="store_true",
                       help=f"ignore what {STATE_FILE} knows, ask yt-dlp again")
        p.add_argument("--quiet-skip", action="store_true",
                       help="no output for videos whose .nfo exists")
        epdata_opts(p)
    p = sub.add_parser("list-download-metadata",
                       help="write Kodi .nfo and image files for all videos of an index page")
    list_opts(p)
    meta_opts(p)
    p = sub.add_parser("list-download-all",
                       help="list-download, then Kodi metadata for the episodes it downloaded")
    list_opts(p)
    dl_opts(p)
    p = sub.add_parser("download-metadata",
                       help="write Kodi .nfo and image files for URL, or URLs from stdin")
    p.add_argument("url", nargs="?", help="Mediathek URL, or a file name (.mkv/.nfo, with or "
                                          "without extension) known in the state file")
    p.add_argument("--series-url", help="series page for tvshow.nfo/poster/fanart "
                                        "(default: found from the episode URL)")
    meta_opts(p)
    p = sub.add_parser("download-all", help="download URL (or URLs from stdin), then write its Kodi "
                                            ".nfo and images")
    p.add_argument("url", nargs="?", help="Mediathek URL, or a file name (.mkv/.nfo, with or "
                                          "without extension) known in the state file")
    p.add_argument("--series-url", help="series page for tvshow.nfo/poster/fanart "
                                        "(default: found from the episode URL)")
    dl_opts(p)
    p = sub.add_parser("download", help="download URL (or a .nfo's <mediathekurl>), "
                                        "or URLs / .nfo files read from stdin")
    p.add_argument("url", nargs="?", help="Mediathek URL, or a file name (.mkv/.nfo, with or "
                                          "without extension) known in the state file or a .nfo "
                                          "with <mediathekurl>")
    p.add_argument("-o", "--output", help="output .mkv (default: <title>.mkv)")
    p.add_argument("--info-json", help="use an existing 'yt-dlp -J' output instead of URL")
    dl_opts(p)

    # Windows: console/pipe encodings are often not UTF-8; never die on a title
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    if len(sys.argv) < 2:
        ap.print_help()
        return 2
    if "--debug" in sys.argv[1:]:
        globals()["DEBUG"] = True
        sys.argv = [x for x in sys.argv if x != "--debug"]
    a = ap.parse_args()
    if a.cmd and a.cmd not in ("selfupdate", "list-validate"):
        migrate_state_file()
    if hasattr(a, "index_url"):
        a.index_urls = list(dict.fromkeys(a.index_url)) or from_file_urls()
        bad = [u for u in a.index_urls if not re.match(r"https?://", u)]
        if bad:
            sys.exit("error: not an http(s) URL" + ("" if a.index_url else f" in {FROM_FILE}")
                     + ": " + ", ".join(repr(u) for u in bad))
        a.index_url = a.index_urls[0]       # series page for tvshow.nfo
    if getattr(a, "epdata", None):          # also for the ARD list rules
        globals()["EPDATA_FILE"] = a.epdata
    a.output = getattr(a, "output", None)
    a.info_json = getattr(a, "info_json", None)
    if a.cmd == "info":
        a.index_urls = from_file_urls()
        a.index_url = a.index_urls[0]
    a.state = State() if a.cmd in ("info", "list-download", "list-download-metadata", "list-download-all",
                                   "download-all",
                                   "list-title",
                                   "download", "download-metadata") else None
    if hasattr(a, "ov_lang"):               # remembered per directory
        settings = a.state.data.setdefault("settings", {}) if a.state else {}
        if a.ov_lang:
            a.ov_lang = a.ov_lang.strip().lower()
            if a.state and settings.get("ov_lang") != a.ov_lang and not getattr(a, "dry_run", False):
                print(f"ov-lang: {a.ov_lang} (remembered in {STATE_FILE})", file=sys.stderr)
                settings["ov_lang"] = a.ov_lang
                a.state.dirty = True
                a.state.save()
        else:
            a.ov_lang = settings.get("ov_lang") or "eng"

    if a.cmd == "list":
        for u in list_index_urls(a):
            print(u, flush=True)
        return 0
    if a.cmd == "list-validate":
        return list_validate(a.print_current)
    if a.cmd == "mtvdl-convert":
        return mtvdl_convert(a.files, a)
    if a.cmd == "epdata-rename":
        return epdata_rename(a)
    if a.cmd == "purge":
        return purge(a)
    if a.cmd == "ignore":
        return ignore(a)
    if a.cmd == "info":
        return info_cmd(a)
    if a.cmd == "fix-subs":
        return fix_subs(a)
    if a.cmd == "selfupdate":
        return selfupdate(a.yes)
    if a.cmd == "list-title":
        return list_titles(not_ignored(list_index_urls(a), a.state), a)
    if a.cmd == "list-download":
        urls = list_index_urls(a)
        return download_many(urls, a)
    if a.cmd == "list-download-all":
        urls = list_index_urls(a)
        a.new_downloads = []
        rc = download_many(urls, a)
        if not a.new_downloads:
            print("=== no new episodes, no metadata to write", file=sys.stderr)
            return rc
        print(f"=== metadata for {len(a.new_downloads)} new episode(s)", file=sys.stderr)
        a.force = False
        return max(rc, metadata_many(a.new_downloads, a, series_url=a.index_url))
    if a.cmd == "list-download-metadata":
        urls = list_index_urls(a)
        return metadata_many(urls, a, series_url=a.index_url)
    def args_or_stdin():
        items = [a.url] if a.url else [l.strip() for l in sys.stdin
                                       if l.strip() and not l.lstrip().startswith("#")]
        return resolve_targets(items, a.state or State(), a)
    if a.cmd == "download-metadata":
        return metadata_many(args_or_stdin(), a)
    if a.cmd == "download-all":
        urls = args_or_stdin()
        rc = download_many(urls, a)
        print(f"=== metadata for {len(urls)} video(s)", file=sys.stderr)
        a.force = False
        return max(rc, metadata_many(urls, a))
    if a.cmd == "download":
        if a.url and (not re.match(r"https?://", a.url) or "ardmediathek.de/film/" in a.url):
            nfo_urls = resolve_targets([a.url], a.state or State(), a)
            if len(nfo_urls) == 1:
                a.url = nfo_urls[0]
            else:                       # several episodes in one .nfo
                if a.output:
                    ap.error("-o needs a single URL")
                return download_many(nfo_urls, a)
        if a.url or a.info_json:
            try:
                return download_one(a.url, a)
            finally:
                if not a.dry_run:
                    a.state.save()
        if a.output:
            ap.error("-o needs a single URL")
        return download_many(args_or_stdin(), a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())

# ============================================================================
# PROMPTS TO REPRODUCE THIS SCRIPT (version 84)
# ----------------------------------------------------------------------------
# MAINTENANCE RULE: whenever a new version of this script is generated,
#   1. increase VERSION and add an entry to the CHANGELOG at the top,
#   2. update this prompt list so that it, given alone to an assistant,
#      reproduces the new version (merge new requirements into the prompts,
#      do not just append a history of fixes).
#
# Prompt 1:
#   Write a Python 3 program "mttool.py" (formerly mediathek_mkv.py; a
#   state file .mediathek_mkv.json found in the current directory is renamed
#   to .mttool.json, warning if both exist) using only the standard
#   library plus the command line tools yt-dlp and ffmpeg (no other packages).
#   First CLI argument is a command; no argument prints the usage:
#     info [--refresh] [--update]
#                               status of the series of this directory, from
#                               the state file; index pages only from
#                               00from.txt (no URL argument). No state file:
#                               list all pages and store all .nfo data
#                               (yt-dlp META_FIELDS subset as "meta",
#                               availability() as "avail"; one at a time,
#                               saved every 20), also for older state files
#                               whose listed, not expired entries lack it.
#                               --refresh: list again (new/removed/expired
#                               handling as for list-download*), fetch data
#                               only for videos without. --update: all "new"
#                               -> "current" (logged). Output: each page's
#                               stored summary line, a counts line (known,
#                               listed now, new/current/expired, ignored,
#                               numbered/without number, downloaded/.nfo),
#                               then sections "new", "expiring within 48
#                               hours" (end date <= now+48h, local time
#                               first, sorted; marks "end date passed" and
#                               "not listed anymore"), "expired but
#                               downloaded", "untracked" (*.mkv no entry
#                               knows), lines "<name> [mkv:downloaded|-
#                               nfo:written|- images:N|-]"; name = the file
#                               stem or the name it would get.
#     list INDEX_URL            print the play URLs of an ARD/ZDF/ARTE index page
#     list-title INDEX_URL      print the file names list-download would
#                               create, each prefixed by source_label()
#                               padded to 8 ("ARD", "ZDF", "ARTE",
#                               "ZDF/ARD", "ZDF/ARTE", "ARD/ZDF" ...;
#                               --url: "<label> name TAB video URL"),
#                               using only yt-dlp metadata
#                               (--print with title/series/season/episode,
#                               one at a time; stored "meta" if known);
#                               note on stderr if a file exists or would be
#                               renamed
#     list-download INDEX_URL   download all of them (accepts the same
#                               download options as download, except -o and
#                               --info-json)
#     list-validate             run "list" on stored test pages, compare
#     download [URL]            download URL, without URL read URLs line by
#                               line from stdin (skip blank and # lines);
#                               URL or a stdin line not starting with
#                               http(s):// is a file name (.mkv, .nfo or no
#                               extension; also for download-metadata and
#                               download-all): URL(s) from the state file
#                               (file/nfo name, else .id base name: all of
#                               them, with a note, else the name a not yet
#                               downloaded entry with "meta" would get), else <mediathekurl> of
#                               that .nfo / NAME.nfo; else "error: NAME:
#                               neither a URL nor a file name known …",
#                               skipped (exit 1 if nothing is left)
#   Multi-downloads continue after failures, print a summary, exit 1 if any
#   failed. Must also work on Windows: call yt-dlp with --encoding utf-8 and
#   read its output as UTF-8, set stdout/stderr errors="backslashreplace".
#     download-metadata [URL]   (URLs from stdin without URL) and
#     --quiet-skip              (download and metadata commands): hold
#                               back each "=== [n] URL" line and print it
#                               only before the first other output for that
#                               video; drop "skip: ..." lines; the final
#                               "=== N ok" line adds "(K skipped quietly)".
#     Subtitle times: subtract TTML ebuttm:documentStartOfProgramme (e.g.
#                               10:00:00:00); then offset = the whole-hour
#                               value (from the cues' floor hours, or 0)
#                               under which most cues lie in -1 s .. video
#                               end + 60 s; if better than 0 subtract it and
#                               drop cues still outside -1 s .. video end
#                               (strays before the programme start, credits
#                               after the video's end) (note).
#     fix-subs [--dry-run]: MKV names from stdin (raw bytes, os.fsdecode,
#                               any encoding); print OK / NEEDFIX (dry run)
#                               / FIXED <name> (name bytes as given), errors
#                               as ERROR <name>: ... on stderr. Video
#                               duration from ffprobe (stream DURATION tag);
#                               a file needs fixing if any subtitle packet
#                               starts after video end + 60 s; offset per
#                               track as above from all its packet times;
#                               ffmpeg -map 0 -c copy -bsf:<i> "setts=ts=
#                               PTS-<off>/TB,noise=drop=lt(pts\,-1/tb)+
#                               gt(pts*tb\,<video end>)" (no text round trip:
#                               ffmpeg's ASS writer clips times at
#                               9:59:59.99), dispositions per stream kept,
#                               into .fixsubs.<name>; check the new
#                               duration (<= video + 120 s), keep mode/owner, os.replace over
#                               the original (atomic).
#     list-* commands: INDEX_URL... optional (several pages of one series),
#                               default all non-comment lines of 00from.txt
#                               in the current directory (first word each).
#                               Each page listed in turn ("=== index URL"
#                               when several), videos combined in that order,
#                               each video id once ("=== N videos from K
#                               index pages"); the state keeps each page's
#                               list; the first page is the series page for
#                               tvshow.nfo. A single video URL (ARD /video/,
#                               ZDF /play|video/a/b/c, ARTE /videos/<pid>)
#                               lists just itself; a non-http(s) entry stops
#                               with an error naming it.
#     ignore URL|NAME           URL (entry created if unknown) or file name
#                               (.mkv/.nfo optional; matching file/nfo, else
#                               base; several videos -> error asking for the
#                               .id name or URL). Files present (own_files
#                               of its name + its .nfo): list, ask y/N,
#                               delete or leave untracked. Drop file/nfo/
#                               downloaded/metadata, set "ignored", log.
#                               Ignored URLs are dropped silently from all
#                               download/metadata/list-title runs and do not
#                               count for same-name groups. If its files are
#                               gone and exactly one other non-ignored entry
#                               of the same base remains, named <base>.id*,
#                               and no plain <base> files exist: rename its
#                               files to <base>... and update the entry.
#     purge NAME [--dry-run] [--yes]: NAME without .mkv; delete every file
#                               NAME + "." or "-" ... whose longest MKV-name
#                               prefix is NAME or NAME.id* (or none), remove
#                               state entries with base NAME or file/nfo
#                               NAME(.id*).mkv/.nfo, log "purged" (log kept);
#                               list first, ask y/N unless --yes.
#     <mediathekurl>URL</mediathekurl> in every .nfo written (the URL as
#                               listed/given); metadata commands add it to
#                               existing .nfo of known URLs in place (before
#                               the closing root tag, nothing else changed;
#                               not for .nfo shared by several URLs or with
#                               several root blocks). Likewise availability
#                               (ISO times as given; the tags are replaced
#                               when they differ from the stored/fetched
#                               ones): <mediathekfrom>, <mediathekuntil>,
#                               ARD <mediathekbroadcast>,
#                               <mediathekloginonlyuntil>.
#                               ARD pages/ard/item/<id>: widgets[0]
#                               broadcastedOn (broadcast), availableTo,
#                               loginOnlyUntil; from = the entry's "added"
#                               as UTC (ARD has no online-since date; meta
#                               broadcastedOnDateTime is an older
#                               broadcast). Stored with "avail_v": 3; v1
#                               or an empty v2 "avail" is fetched again; a
#                               failed lookup is not stored. All page
#                               fetches retry on HTTP 429/503 (Retry-After
#                               or 5*2^n s, max 120 s, 6 tries; per-host
#                               pause shared by threads). ZDF video page:
#                               "uploadDate" (else editorialDate), "expires"
#                               (else endDate); ARTE player config
#                               data.attributes.rights begin/end.
#     download-all [URL]        download (URL or URLs from stdin, same
#                               options, no -o), then download-metadata for
#                               all these URLs (existing .nfo are skipped).
#     list-download-all INDEX_URL: list-download (same options), then
#                               list-download-metadata for just the episodes
#                               this run actually downloaded (with
#                               --dry-run: those it would download); print
#                               "no new episodes" if none.
#     list-download-metadata INDEX_URL: no video, write Kodi files next to
#                               where download puts the MKV (same name):
#                               from "yt-dlp --print" of id, title,
#                               description, series, season/episode numbers,
#                               timestamp/upload_date, duration, thumbnails,
#                               age_limit. Episodes (season and episode known,
#                               same fallbacks as for file names): <name>.nfo
#                               as <episodedetails> (title = cleaned episode
#                               title, showtitle, season, episode, plot,
#                               runtime in minutes, mpaa "FSK N", aired,
#                               studio ZDF/ARD/ARTE, uniqueid) and
#                               <name>-thumb.jpg; tvshow.nfo, fanart.*,
#                               poster.* in the folder only if missing.
#                               Movies: <movie> nfo (premiered instead of
#                               aired), <name>-poster.*, <name>-fanart.*.
#                               Images: largest 16:9 and largest portrait-like
#                               (width/height or ZDF ?layout=WxH), keep JPEG
#                               and PNG, convert others with ffmpeg to JPEG.
#                               Retry truncated/timed-out/5xx image downloads
#                               (4 tries; the warning names the target file).
#                               Download images before writing the
#                               .nfo; if one still fails, remove this video's
#                               images, write nothing, count it as failed (and
#                               don't record it in the state file) so the next
#                               run retries; HTTP 4xx images only a warning.
#                               Skip existing .nfo unless --force; --dry-run.
#                               Series level (once per run, after the first
#                               episode): tvshow.nfo (title, plot, studio),
#                               fanart.*, poster.* from the series page: the
#                               index URL, --series-url, or found from the
#                               episode (ZDF /play/serien/<s>/ -> /serien/<s>;
#                               ARD: first /serie/<show>/staffel-N/... link
#                               on the episode page; ARTE: the RC on the
#                               episode page whose playlist contains it).
#                               Plot: longer of meta description and
#                               og:description (ARTE: player API
#                               description); title: og:title without
#                               " - Staffel N"/"... jetzt streamen". Images:
#                               ZDF og:image asset name, largest 16:9 layout
#                               found in the page, poster ~1152x1296 if it
#                               exists (HEAD) else largest portrait layout;
#                               ARD og:image /img?url=<image service> with
#                               w=1920; ARTE og:image. Fall back to episode
#                               images. Write if missing, with --force, or
#                               when tvshow.nfo is ours without <plot>. A
#                               failed series image counts as failed and
#                               removes a tvshow.nfo written in this run.
#     mtvdl-convert FILE.mp4 ...  convert mtv_dl downloads for Kodi; reject
#                               arguments that are not plain file names in
#                               the current directory. Per X.mp4 use X.srt,
#                               X.xml/X.ttml (EBU-TT-D: converted with the
#                               TTML parser into a coloured ASS track before
#                               the SRT; SRT generated from it if no X.srt)
#                               and X.nfo if present (warn otherwise). The
#                               mtv_dl .nfo is a <movie> (uniqueid
#                               type=hash, title, tagline = MediathekView
#                               topic, plot, studio, aired, country). Title
#                               from the .nfo, else from the file name
#                               ("2024-06-06 19_40_00 Das Haus am Hang (1_6)"
#                               -> "Das Haus am Hang (1/6)"). Rules (expected
#                               to grow): "(k/M)" -> episode k, "(S01/E09)"
#                               -> S01E09, "Staffel N" -> season, season
#                               default 1; if the title starts with the
#                               current directory's name ($PWD if it is the
#                               same directory, else the physical one;
#                               without a trailing year: "Ostfriesenkrimis.
#                               2017", "(2017)", "_2017" -> Ostfriesenkrimis;
#                               note on stderr if neither the title starts
#                               with it nor the series found equals it; compared on
#                               lower-case letters/digits only), that name
#                               ("_" -> " ") is the series and the rest the
#                               episode title ("Diese Drombuschs-Der falsche
#                               Weg (S04_E04)-0927145264" in Diese_Drombuschs
#                               -> Diese_Drombuschs.S04E04.Der_falsche_Weg;
#                               strip a trailing "-<6+ digits>" id from file
#                               names); else "Series - Episode title" splits,
#                               (if still no episode: "Folge N" (also
#                               "Folge: N", "Folge #N") in the title
#                               or at the start of the plot, optionally after
#                               a rerun marker "WH", "Wdh.", "Wiederholung:"
#                               -> S01ENNNN with
#                               four digits when no season is given; if a
#                               series is recognised but no number exists:
#                               Series.YYYY-MM-DD.Title with the broadcast
#                               date, .nfo without season/episode),
#                               else tagline is the series unless it contains
#                               " - " (a category). Output .out/
#                               Series.SxxEyy[.Episode_title].conv.mkv (the
#                               ".conv" keeps download & co. from treating
#                               the episode as present; .nfo likewise
#                               .conv.nfo): ffmpeg
#                               -map 0:v -map 0:a + SRT, copy, -c:s srt,
#                               -sub_charenc CP1252 if the SRT is not UTF-8,
#                               language=deu on the SRT and on audio streams
#                               without language; and .out/<same>.nfo as
#                               <episodedetails> (title = episode title or
#                               "Folge k", showtitle, season, episode, plot,
#                               year from "(YYYY)"/"Fernsehfilm ... YYYY" in
#                               the plot, aired date, studio, uniqueid with
#                               the original type; an XML comment keeps
#                               the full aired time and the geo "country"
#                               of mtv_dl, which Kodi has no field for),
#                               .out/tvshow.nfo if
#                               missing (a category tagline as <genre>).
#                               Skip existing .mkv; never touch
#                               sources; write via a temp name; --dry-run.
#     selfupdate [--yes]        fetch https://raw.githubusercontent.com/te36de/
#                               vibecoding/main/mediathek/mttool.py,
#                               compare its VERSION with the running one,
#                               print "ok" if not newer; else print the
#                               changelog entries of the newer versions, check
#                               that the file compiles, ask y/N (no terminal:
#                               require --yes), keep the old file as
#                               <name>.v<old version> and atomically replace
#                               the running script (keeping its permissions).
#
# Prompt 2 (list):
#   ZDF index pages, e.g. https://www.zdf.de/james-bond-filme-collection-100
#   (movies) and https://www.zdf.de/serien/ludwig-moerderische-raetsel-100,
#   https://www.zdf.de/serien/doppelhaushaelfte-102 (series). Take direct
#   /video/<section>/<parent>/<slug> and /play/... links from the raw HTML
#   (also inside escaped Next.js JSON) and output them as
#   https://www.zdf.de/play/...; skip slugs starting with "trailer" unless
#   --trailers. For /filme/<slug>-movie-NNN links without a direct link,
#   fetch the movie page and build the play URL from heroVideo.canonical
#   (fallback: tracking target_url). Series pages (/serien/): read the season
#   numbers from "vodSeasons" ("number":N,"title":..,"countEpisodes") and
#   fetch <page>?staffel=N for every season; check every video page for its
#   "episodeInfo" (seasonNumber/episodeNumber, located after
#   "canonical":"<slug>"), keep only numbered episodes (others need
#   --extras), sort by season/episode. Fetch pages one at a time.
#   https://www.zdf.de/filme itself has no links in its HTML (rows come from
#   api.zdf.de in the browser): read https://www.zdf.de/mediathek-sitemap.xml,
#   fetch its part sitemaps, take every distinct
#   https://www.zdf.de/filme/<slug>-movie-NNN <loc> (not /video/filme/...,
#   film series), drop trailer slugs unless --trailers, resolve each like a
#   movie link, remembered in the state as "zdf_movies" {movie path: play
#   URL} (also with --dry-run only in memory; dropped when gone from the
#   sitemap; failures not remembered), so later listings fetch only new
#   movie pages ("zdf: Filme (sitemap): N movie pages, K known, fetching M"); summary "zdf: Filme (sitemap): N videos listed; ...; skipped
#   T trailers (--trailers), X without video".
#   ARD Mediathek series pages, e.g. https://www.ardmediathek.de/serie/
#   babylon-berlin/staffel-1/Y3JpZDovL2Rhc2Vyc3RlLmRlL2JhYnlsb24tYmVybGlu/1,
#   or short show URLs like https://www.ardmediathek.de/inallerfreundschaft
#   (use the first /serie/<show>/staffel-N/<id>/ link on that page, the "Zu
#   den Staffeln" link): get https://api.ardmediathek.de/page-gateway/pages/
#   ard/grouping/<id>?seasoned=true&embedded=true; its widgets with
#   compilationType itemsOfSeason ("Staffel N", "Staffel N mit
#   Audiodeskription") and itemsOfShow (everything, incl. extras) hold
#   teasers (id, longTitle "Folge 1131: Titel (S29/E01)", coreAssetType
#   EPISODE/SECTION/EXTRA_TRAILER/EXTRA_*, links.target.partner); fetch the
#   remaining pages via the widget's links.self.href with pageNumber and
#   pageSize=200. Build /video/<show>/<slug of longTitle>/<partner>/<id>,
#   numbers from "(Sxx/Eyy)"; EXTRA_TRAILER only with --trailers, other
#   EXTRA_* only with --extras; versions only with --variants: AD season
#   widgets ("Staffel N mit Audiodeskription"), or titles with (mit)
#   Audiodeskription, (mit) Gebärdensprache, Originalversion, OmU,
#   Hörfassung, (in) klare(r)/leichte(r)/einfache(r) Sprache, mit ...
#   Untertiteln as a separate part of the title only: in brackets, or split
#   off by - | : · at its start or end, any case/spacing ("Klare Sprache
#   beim Mord" is an episode); in slugs only at the end. The same rule for
#   trailers by title (ARTE: Trailer/Teaser/Bande-annonce); slugs only
#   "trailer-..." 
#   with --variants; list an episode with identical (Sxx/Eyy) and title only
#   once. Original versions (widget "Staffel N Originalversion" or title
#   "... - (Originalversion)", coreAssetType EXTRA_BONUS_CONTENT) are not
#   listed (only with --variants): download of an ARD episode looks up its
#   OV (pages/ard/item/<id> -> show.id = grouping id; OV teaser with the
#   same title minus the OV marker, else the unique same (Sxx/Eyy)), takes
#   the OV's lowest HLS variant with audio (same AAC in all variants), checks
#   its duration (+-2 s), and muxes only its audio as the first, default
#   track, language --ov-lang (default eng, ARD only says "ov"; a given
#   --ov-lang is stored in the state file as "settings": {"ov_lang"} and used
#   when a later command has none; not stored with --dry-run), title
#   "English (Originalversion)"; --no-ov disables it; failures only warn. Must find all 1155 episodes of In aller Freundschaft.
#   ARD collections /sammlung/<slug>/<id>: pages/ard/editorial/<id>?embedded=
#   true, its widgets paged like above (the API gives 100 per page; video id
#   = teaser links.target.urlId/id, as collection teaser ids can be
#   "<collection id>:<n>", for series too; teasers of type "compilation"
#   (target href .../pages/ard/compilation|editorial/<id>) are other
#   collections: list their videos instead, recursively, each once); show
#   slug from each teaser's show.title; ignore coreAssetType there (real
#   episodes are typed as bonus content), skip only versions and trailers by
#   title; no SxxEyy: keep ARD's order. Summary line: "<title>: N videos
#   listed; numbered: S seasons, E episodes; X without number; skipped ...". Titles with "Pen&Paper"/"Pen &
#   Paper" (any case/spacing) count as extras (--extras), in series and
#   collections; "(Fassung ab 16)" is no version.
#   If the API fails, fall back to the older method (also skipping entries
#   whose yt-dlp title is a version):
#   combine "yt-dlp --flat-playlist -J URL" with the
#   /video/<show>/<slug>/<channel>/<id> links of the page and of all its
#   season pages (/serie/<show>/staffel-N/<id>/N, same show only), since
#   yt-dlp misses specials. Deduplicate by the video id (last path
#   component). Episode numbers from the slug (-sNN-eNN, else from the
#   yt-dlp entry), sort by them, then specials (no number). Slugs ending in
#   -audiodeskription, -mit-gebaerdensprache etc. are separate versions on
#   ARD: only with --variants; trailers only with --trailers. Print a summary
#   of what was found and skipped to stderr.
#   ARTE collections, e.g. https://www.arte.tv/de/videos/RC-028051/mix-tape/
#   and https://www.arte.tv/de/videos/RC-027513/twin-peaks/: the page HTML
#   only holds the first season, so use the player API
#   https://api.arte.tv/api/player/v2/playlist/<lang>/<RC> (data.attributes:
#   metadata.title, metadata.config.nextPage, items[].providerId/title/
#   link.url). Take the RC-NNNNNN ids linked from the page; those whose
#   items share the 6-digit programme series number with the main
#   collection, or whose title starts with the main title without
#   " - Staffel N", are season sub-collections (others are recommendations,
#   e.g. "Westend Girl"). Order collections by RC number, items by the
#   "(k/M)" in their title, deduplicate by programme id, skip trailers
#   unless --trailers.
#   ZDF and ARTE print the same summary line as ARD (stderr): "zdf: <title>:
#   N videos listed; numbered: S seasons, E episodes; X without number;
#   skipped T trailers (--trailers), X extras (--extras)" (ZDF title: og:title
#   without " - ZDF..."/" - Staffel N"; ARTE: title without " - Staffel N",
#   numbered = "(k/M)" titles, season from "Staffel N" else collection order,
#   only trailers skipped, then "; sub-collections: <title> [count], ...").
#
# Prompt 3 (list-validate):
#   Store a table VALIDATE {index_url: [expected play URLs]} in the script
#   (the 25 James Bond movies, 6 Ludwig episodes, 43 Doppelhaushaelfte
#   episodes, Babylon Berlin: 49 episodes; In aller Freundschaft as a number:
#   at least 1155 episodes), run list on each,
#   (ARTE: Mix Tape 8, Beforeigners 12, Twin Peaks 48), compare as sets of
#   video ids (ARTE programme id, else last URL path component; report missing,
#   extra, duplicates), --print-current prints the current results as a new
#   table.
#
# Prompt 4 (download: formats):
#   Run "yt-dlp -J" (or use --info-json FILE), analyse the formats and
#   download each chosen format separately with
#   "yt-dlp --load-info-json info.json -f ID". Video: highest resolution,
#   even if only available with muxed audio (ZDF 4K is a progressive HEVC
#   mp4) -- then only its video stream is used; ties:
#   codec (HEVC = vcodec hev1/hvc1/hevc/h265/dvh1/dvhe, before H.264 =
#   avc1/avc3/h264, before AV1, VP9; --prefer-codec, default hevc, moves a
#   family or prefix to the front), fps, video-only, language_preference,
#   bitrate;
#   --max-height N limits the resolution; --720p: at most 1280x720 (width
#   and height), avc1 preferred unless --prefer-codec is given, max-height
#   720 unless --max-height is given; nothing fits: the smallest, warning. Audio: every distinct track
#   (key: language + track name; the name is the HLS rendition name in the
#   format_id, e.g. hls-audio0-TV_Ton-11, VOA-STA-audio_0-Deutsch__
#   Audiodeskription_, because ARTE puts the same format_note on all tracks),
#   one copy each, preferring the copy from the same HLS master as the video.
#   Classify: audio description (Audiodeskription|audio desc|AD), original
#   (Original|OV|OmU), German, other. Order: original language, German,
#   other languages alphabetically; within one language the plain track
#   before AD. If no audio-only formats exist use the muxed audio.
#
# Prompt 5 (download: subtitles):
#   Per subtitle language (order like audio: original language first, then
#   German, then others; plain before SDH/forced) create an ASS and an SRT
#   track. Download subtitles through yt-dlp (--skip-download --write-subs
#   --sub-langs ^key$ --sub-format ext) because ARTE serves them as HLS
#   playlists. Parse them yourself (ffmpeg cannot read VTT with STYLE
#   blocks): EBU-TT-D/TTML (ZDF: styles textYellow etc., regions top/bottom,
#   textAlign, cellResolution/fontSize, several colours per cue, <br/>) and
#   WebVTT (STYLE ::cue(.class){color:..}, <c.class.bg_black>, <i>,
#   entities, align:/line: settings, X-TIMESTAMP-MAP header, repeated cues
#   from merged segments) and SRT. Preference TTML > VTT > SRT. Write ASS
#   1920x1080, Verdana, size from cellResolution, BorderStyle 3 with
#   semi-transparent black box (like ZDF), per-span \c colours, \i,
#   \an for position; write SRT as plain text (only <i>). Skip subtitles
#   without cues with a warning. Detect SDH (hoh|sdh|cc|sme|acc,
#   Hoergeschaedigte) and forced (forced|erzwungen); track titles like
#   "Deutsch SDH (ASS)", add the subtitle key when a language has several
#   plain tracks.
#
# Prompt 6 (download: muxing and files):
#   Mux with "ffmpeg -c copy" into MKV: video, audio tracks, subtitle tracks
#   in the above order, language tags, titles; first audio track default,
#   AD visual_impaired, SDH hearing_impaired, forced forced. Default subtitle:
#   the forced ASS in the language of the default audio track, else the
#   German forced ASS. Work in a temp dir under ./.tmp/ (next to the output),
#   move the MKV into place only after a successful mux, remove .tmp when
#   empty, --keep keeps it, --dry-run only prints the plan. Echo every
#   external command with a leading "+". Output name: title with " - " ->
#   "." and spaces -> "_" (":" counts as " - ", other unsafe characters ->
#   "_"; " | ", " · ", " • ", " – ", " — " count as " - "); series
#   episodes as Series.SxxEyy.Episode_Title.mkv using
#   season_number/episode_number from yt-dlp or, for ZDF /serien/ URLs, the
#   episodeInfo of the episode page, for ARD the -sNN-eNN in the URL slug,
#   for ARTE the title "Series - Staffel N (k/M)" or "Series (k/M)" (if
#   yt-dlp's title is only the episode name, take metadata.title from
#   https://api.arte.tv/api/player/v2/config/<lang>/<programme id>)
#   (series name from yt-dlp or the URL: ZDF /serien/<name>-NNN/, ARD
#   /video/<show>/). ZDF /play|video/filme/... and /play|video/serien/
#   collection-index-page-... videos are never episodes (yt-dlp's numbers
#   there are ZDF's year + running number). Remove from the episode title what the name already
#   says (series name only as a separate part, "Folge N", "Staffel N",
#   "Episode N", "Season N",
#   "S01E02", "(3/8)" and the separators around them); if nothing is left,
#   name the file just Series.SxxEyy.mkv. Before downloading skip if the
#   result exists; if it exists under an older name (plain title, the
#   underscore name without SxxEyy, or SxxEyy with the uncleaned title)
#   rename it and skip.
#   -o OUT.mkv sets the name explicitly (single download only).
#
# Prompt 6b (local state):
#   Keep .mttool.json (JSON, current directory, written atomically
#   via temp file + rename, saved after each episode; an unreadable file is
#   kept as .bad and a new one started): "series" {index URL: {"episodes":
#   [video keys], "updated"}}, "episodes" {video key: {"url", "file" (MKV
#   name), "nfo", "is_episode", "downloaded", "metadata"}}, "log" [{"time",
#   "event", ...}]. list-download and list-download-metadata record the
#   episode list of the index URL and log "series added" the first time,
#   then "episode added" / "episode removed" (with the file name if known)
#   for every change, also printed. Log "downloaded", "metadata" (an .nfo
#   written) and "renamed" (older file name). download, list-download,
#   download-metadata, list-download-metadata: if the state knows the file
#   (.nfo) of an episode and it exists, skip without yt-dlp (metadata: and
#   tvshow.nfo exists for episodes); if it was downloaded/written before but
#   is gone, warn "seemingly deleted" and do not fetch it again. list-title
#   prints known names without yt-dlp. --refresh ignores the state. Not in
#   --dry-run.
#   Every entry also stores the .nfo data: "meta" (yt-dlp fields id, title,
#   description, series, season/episode number, timestamp, upload/release
#   date, duration, thumbnail(s) trimmed to url/width/height/id/preference,
#   webpage_url, channel, extractor_key, age_limit, display_id; "meta_time")
#   and "avail" (availability dates, {} if none), from downloads (yt-dlp -J),
#   info and the metadata commands; .nfo files are built from it (yt-dlp only
#   if missing or with --refresh/--force), list-title names come from it.
#   "status": a video never seen before gets "new" (and "added"); entries
#   without status (older files) count as "current"; only info --update
#   moves new -> current. After listing (not list-title, not --dry-run),
#   every not ignored, not expired video that was in some stored page list
#   (or flagged "unlisted") but in none now: end date (avail mediathekuntil)
#   passed -> "expired" ("expired" time, log, "expired: NAME (as
#   scheduled, …)"); else yt-dlp --print id: found -> keep, flag "unlisted"
#   (cleared when listed again), print "diagnostic: NAME: not listed anymore
#   (available until …|no end date known), but yt-dlp still finds it";
#   not found -> "expired" with the error as diagnostic. Series entries keep
#   the listing's summary line ("summary", stderr captured while listing).
#   Entries keep "list_title", the title the index page listed (ARD teaser
#   title or, without the API, yt-dlp's flat-playlist title; ARTE playlist
#   title; ZDF none); messages name a video "<file or title> (URL)" with
#   it, or the stored yt-dlp title: "=== [n] URL (title)" headers, info
#   fetch warnings (last line of yt-dlp's error without "ERROR: [Extractor]
#   <id>: " and "(caused by ...)"), expiry diagnostics, info names
#   of entries without "meta".
#   The file was named .mediathek_mkv.json before: rename it when found
#   (not for selfupdate/list-validate), warn and use .mttool.json if both.
#
# <year> in every .nfo (after <title>): production_year(): description
#   start matching YEAR_DESC_RE ("Spielfilm|Fernsehfilm|Kinofilm|...|Krimi
#   ... <country> 19xx/20xx", up to 60 chars), else for ZDF
#   /play|video/filme/<slug>-movie-NNN the page https://www.zdf.de/filme/
#   <slug>-movie-NNN, "productionPeriod":{"label":"2024"}; cached in the
#   entry's meta "production_year" ("" = none; a failed fetch is not cached);
#   added in place to existing .nfo without <year> when meta is stored.
#   Movies (Mediathek name without season/episode, no epdata match) are
#   named "<name>.<year>" when a year is known and the name does not
#   already end with it; "<name>" is then an older name. Meta also keeps
#   "production_year_from" (description / ZDF movie page / none); --debug:
#   "debug: <name> - year Y from <from>" or "... - no year found (<from>)",
#   once per URL and run. A movie title ending in "(19xx|20xx)" gives the
#   note "note: 'T' (URL): title ends in (Y), probably a series episode
#   (series not recognized)" (list-title notes, else only with --debug).
#
# Server requests: never in parallel (PARALLEL = 1; ZDF answered bursts
#   with HTTP 429 for minutes). HOST_GAP {"zdf.de": 1}: at least that many
#   seconds between two requests (pages, images, HEAD, yt-dlp runs) to such
#   a host, and yt-dlp gets --sleep-requests 1 (YTDLP_SLEEP) for its
#   URLs. Every
#   request goes through throttle(url, how); --debug (anywhere on the
#   command line, removed before argparse; also listed in --help) prints
#   "debug YYYY-MM-DD HH:MM:SS.mmm <http|http (image)|http HEAD|yt-dlp>:
#   URL" to stderr (for yt-dlp --load-info-json runs: the info's
#   webpage_url).
#
# Prompt 6c (epdata.xml series names):
#   epdata.xml (default /usr/local/claude/etc/epdata.xml, --epdata FILE,
#   --no-epdata; Latin-1 as its header says, UTF-8 accepted; tags are series
#   names with _ for spaces; <episodes episode= title= airdate= [titlepart=
#   titleyear= season= seasonepisode= team= director= author=]>). If the
#   Mediathek's series name or the current directory name (without a
#   trailing year) is a series there, name downloads and .nfo
#   F<number>.<title>.<SssEee>:
#   - number: episode ids starting with a digit: at least 4 digits plus
#     their letters (184a -> F0184a); other ids (u3, s2e168a): the number of
#     the numbered episode aired last before it + a, b, c ... (Polizeiruf u3
#     -> F0082a, Tatort s2e168a -> F0168a); never reuse a number.
#   - title: epdata title, titlepart 1/2 as " Teil 1", other titleparts
#     appended; in file names everything but letters, digits and ,!'+&()°
#     becomes _, runs of _ one _ (as tconvert.py).
#   - SssEee as TheTVDB: season/seasonepisode if given, else S<airdate
#     year>E<n-th numbered episode of that year by airdate (ties: number)>;
#     Polizeiruf 110 (EPDATA_ORDINAL_SEASONS) uses S<n-th year with
#     episodes> two-digit; ids not starting with a digit get S00E<n-th of
#     them by airdate>; no airdate: no SssEee. Airdates may be free text
#     like "24. März 2008 (Das Erste) 13. Jan. 2008 (SF)": first date.
#   - matching: drop "Series: " / "Series (20) – " / "Series 82) – " prefix
#     (the number narrows ties by episode id) or " – Series" suffix (any of
#     : - – |), "(1)", "(1/2)", "Teil 1" (part),
#     "(2023)" (year); compare letters/digits only with & = und and 1-12 as
#     words (4 Finger = Vier Finger); epdata "X - Teil 1" counts as X; else
#     a unique close match (difflib 0.85, keys differing in length by at
#     most 3: "Making-of: X" is not X); several hits: narrow by part,
#     year, "Film ... 2006" in the plot (or a year later), air date = the
#     Mediathek date, team surnames in the plot. Versions (klarer Sprache,
#     leichte Sprache, Hörfassung, Audiodeskription, mit ... Untertiteln,
#     Originalversion, OmU) and non-matches keep the Mediathek name (note).
#   - EPDATA_MIN_MINUTES (Polizeiruf 110: 42): when listing ARD (teaser
#     duration), videos of such a series (show title, page title or directory
#     name) shorter than that: not in epdata.xml -> drop silently (count in
#     the summary "N short videos not in epdata.xml"); in epdata.xml ->
#     warning with title, F number, URL and minutes.
#   - notes "no such title in epdata.xml" contain the URL; list-title
#     collects them per video and prints them right before its name.
#   - .nfo: episodedetails with title (epdata), showtitle, season, episode,
#     aired (epdata), originaltitle (Mediathek title), premiered (Mediathek
#     date), director, credits (authors), uniqueid type epdata, plus all
#     usual fields; tvshow.nfo for the series.
#   - epdata-rename [--dry-run] [--series]: for *.mkv in the current
#     directory not yet named F<digits>, match by its .nfo title and plot
#     (else the file name), rename the MKV and all files starting with its
#     name + "." or "-" (longest MKV name wins), keep files whose new name
#     exists, rewrite the .nfo as episode (keeping all fields; update every
#     state entry with that file, several URLs can share one); repair state
#     entries whose file is gone but appears as "old" in a "renamed" log
#     event (follow chains, only if the new file exists); after the
#     summary line list every unchanged file with the reason; update file/
#     nfo/is_episode in .mttool.json and log "renamed", write a
#     tvshow.nfo with title and the most common studio if missing.
#
# Prompt 6d (same name, several videos):
#   Record yt-dlp's "id" and the computed name without .mkv ("base") per URL
#   in .mttool.json (download and metadata). If other URLs have the
#   same base (or point to <base>.mkv / <base>.id*): name every one of them
#   <base>.id<id> (id: non-word characters -> _), for .mkv, .nfo, -thumb ...
#   alike. Files already named <base>.* (not .id*, not belonging to a longer
#   MKV name) belong to the URL whose "downloaded" log event names
#   <base>.mkv (else the only entry pointing to it): rename them to that
#   URL's id (ask yt-dlp --print id if not recorded), log "renamed"; other
#   entries that only pointed to <base>.mkv lose file/nfo/downloaded so they
#   get their own download. The owner's "downloaded" event may name an older
#   file name: follow "renamed" events (old -> file). No plain <base>.* may
#   stay: target exists -> <base>.id<id>.dup<rest> (dup2 ...), owner unknown
#   -> <base>.id-unknown<rest>. Entries named <base>.id* while plain <base>.*
#   files exist are not skipped as known. After download_many, run the
#   metadata for all URLs involved in such a name clash (.nfo/images under
#   their .id names). Entries sharing one file are not skipped as
#   known (download and metadata) so this sorts them out. A URL alone again
#   keeps its .id name. epdata-rename keeps a .id<id> ending. --dry-run only
#   prints "would rename".
#
# Prompt 7:
#   Add a changelog comment at the top (numeric versions) and this prompt
#   list at the end, and keep both updated with every new version.
# ============================================================================
