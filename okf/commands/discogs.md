---
type: CLI Command
title: bloodtag discogs
description: Search the Discogs API for the file's release, score candidate releases, and fill empty canonical fields from the best match. Never overwrites existing values.
tags: [command, write, discogs, backfill, acoustid, recognizer]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag discogs FILE [--token T] [--interval-ms N] [--release-id ID]
                     [--acoustid] [--acoustid-key K] [--fpcalc PATH] [--min-score F]
                     [--recognizer-cmd CMD] [--sibling-hints] [--sibling-dir DIR] [--sibling-index JSONL]
                     [--filename-hints] [--discogs-genre GENRE] [--discogs-style STYLE] [--discogs-year YEAR]
                     [--dry-run] [--force] [--no-backup]
```

Supports the same write flags as [set](set.md). The Discogs token comes from
`--token`, the `DISCOGS_TOKEN` environment variable, or `discogs.token` in a
batch manifest. If no token is available, ask the user for one (Discogs →
Settings → Developers → personal access token) rather than guessing.

# Behavior

Searches the [Discogs API](https://www.discogs.com/developers) using
`album_artist`/`artist` + `album` when present, else `artist` + `track`
(title). Candidate discovery uses a rate-gated fallback ladder aimed at
vinyl/12-inch singles:

1. Structured search with trailing mix/version parentheses or brackets stripped
   from the search title (the full title, including the mix, is still used for
   tracklist scoring). With a non-empty album tag this is the album-constrained
   search, so unofficial scene/Beatport pack names can miss the real single.
2. When that pass is weak, retry as albumless with `artist + track=<base title>`
   and then `release_title=<base title>` plus `artist` when known, covering
   singles whose Discogs release title equals the track title.
3. Free-text `q=<artist> <base title> <mix>` and then
   `q=<artist> <base title>` searches.

The ladder stops as soon as a pass yields a real tracklist match with non-low
confidence. `/database/search` hits are scored on artist alignment � an exact
normalized artist match beats token containment (an exact `"Fire"` credit
outranks an `"Earth, Wind & Fire"` release, while credit variants such as
`"Badman & N.D.X"` vs `"The Badman Presents N.D.X."` can still align), and
unrelated artists are dropped when a known artist is queried in a structured
pass. The top candidates (up to 5 per pass) are fetched and re-scored on artist
match, tracklist match (exact title + mix descriptor > base title > no match),
and audio-duration proximity (file duration is read from the MP3/FLAC/M4A audio
itself; Discogs `MM:SS` track durations are parsed). Earliest year is a
tiebreak among verified matches; when score and year tie, the smaller
`duration_diff_s` wins � a release that actually contains the track always
beats an older `track: null` hit.

Track matching is punctuation-insensitive (`"Damn It"` matches `"Damn' It"`),
preserves mix/version descriptors (`(Fly Version)`, `(Club Mix)`), and
strips Discogs ` (N)` disambiguation suffixes from artist names.
`disc_number`/`disc_total` are only written for multi-disc releases.

It then fills only fields that are currently empty: `title` (from the
matched tracklist title, falling back to the AcoustID title when no tracklist
row matches), `artist`, `album_artist`, `album`, `date`/`year`, `genre` (from
`styles`, fallback `genres`), `comment` (first label catno), and
`track_number`/`track_total`/`disc_number`/`disc_total` from the matched
tracklist position. For backfill purposes, placeholders count as empty:
artist `"Unknown"`/`"Unknown Artist"`/`"Unknown Artists"` (case-insensitive),
genre `"Other"`/`"Unknown"`/`"None"` (case-insensitive), genre/album values
containing URL/domain spam (`www.`, `http://`, `https://`, or common TLDs such
as `.com`/`.net`/`.org`), zero date/year `"0"`/`"0000"`, and generic CD-rip
titles such as `Track 08` or `audiotrack 17`, plus any title still ending in
`.mp3`, `.flac`, or `.m4a`.

A generic `Track NN` title without an artist or a real AcoustID title is not
accepted as confident text evidence: the reported confidence is capped low and
the normal safety guard refuses the write. When AcoustID supplies a real title,
bloodtag uses that title -- not `Track NN` -- for the Discogs tracklist match
and title backfill.

# DJ/ripper title cleanup

Before building search queries or scoring tracklist titles, bloodtag internally
cleans common DJ filename debris without overwriting a non-placeholder stored
`title` tag. It strips leading BPM + Camelot prefixes (`150 - 3A - ...`,
`130 5A ...`), leading track/vinyl positions (`031_`, `208 - `, `08-`,
`A1 - `, `B02-`), trailing `.mp3`/`.flac`/`.m4a` extensions, duplicate copy markers
such as `(1)`, `(unknown mix)`/`(unknown)`, domain tags such as
`(0daymusic.org)`, bare trailing URL/domain spam after whitespace, `.`, or `_`
(for example ` www.0dayrelease.com` or `.0dayrelease.com`), and bracketed
ripper stamps. Musical mix/version
descriptors such as `(Extended Mix)`, `(Vocal Version)`, `(Club Mix)`, and
`(Fly Version)` are preserved for mix-aware tracklist scoring.

# Sibling hints

`--sibling-hints` is off by default. When the file still has no artist after
existing tags (and any AcoustID/recognizer evidence), bloodtag derives a
normalized base title from the non-placeholder title tag or filename, scans the
parent directory's `.mp3`/`.flac`/`.m4a` filenames first, and opens tags only on files
whose filenames derive the same base title. It refuses titles shorter than five
characters and generic placeholders such as `Track 01`, `intro`, `outro`, and
`untitled`; all tagged matching siblings must agree after artist normalization.
An explicit `Artist - Title` prefix in the target filename is a cover-song
guard, so a disagreeing sibling artist is rejected. The unanimous sibling artist
(and the cleaned filename title including its mix descriptor when no real title
tag exists) only seeds the normal Discogs search and confidence scoring -- it is
never blindly copied. Successful use adds a non-fatal `sibling_hint:` warning
naming the source sibling; conflicting sibling artists abort with a warning.

Repeatable `--sibling-dir DIR` implies `--sibling-hints` and adds external roots
that are searched recursively after the immediate parent directory. If Tier 1
finds a unanimous or conflicting matching tagged sibling, external roots are not
consulted. Tier 2 uses filename-first filtering over the recursive index and
opens only same-base-title `.mp3`/`.flac`/`.m4a` candidates through the fast metadata
reader. The same consensus, cover-song, title-length, and tagged-title artist
extraction guards apply across directories; external successes name the full
sibling path in the warning. Batch manifests use top-level `sibling_dirs` and
build that recursive filename index once per batch run.

Repeatable `--sibling-index JSONL` also implies `--sibling-hints` and loads a
pre-built `bloodtag scan --jsonl` inventory as tier 3 after sibling directories.
Batch manifests use top-level `sibling_index`; either form enables sibling hints
by default and is loaded lazily once per command/batch run. Each non-empty JSONL
row must be a scan success row (`ok: true`) with `file` and optional
`fields.artist`/`fields.album_artist`/`fields.title`; empty lines and scan error
rows are skipped, while unreadable files or malformed lines produce non-fatal
warnings. Both the indexed filename and non-generic title tag contribute base
title evidence. Artist evidence prefers a non-placeholder track artist, then a
non-compilation album artist, then an embedded `Artist - Title` title tag. The
indexed audio files are never opened, the target path itself is skipped, and the
same consensus/cover-song guards apply; audit warnings use `from index '...'`.

# Filename hints

`--filename-hints` is off by default and is strictly lower priority than real
tags/patch data, confident non-conflicting AcoustID evidence, recognizer
evidence, and sibling hints. It reuses the normalized filename parser for
`Artist - Title` names, including underscore cleanup, leading track/vinyl/
BPM/Camelot prefix removal, scene-suffix cleanup, domain-spam removal, and
preservation of musical descriptors such as `(Extended Mix)` or `(Fly Version)`.
It skips noisy or generic names: base titles under four non-space characters,
`Track 08`-style placeholders, `Intro`/`Outro`/`Untitled`, bare Camelot keys,
and domain-shaped filenames.

The parsed value only fills `artist` and/or `title` evidence that is still empty
or placeholder after every stronger step. It is always a Discogs search seed,
never direct tag text: normal candidate scoring, confidence, and the `unsafe`
guard still decide whether anything can be written. Successful inference adds a
non-fatal warning such as `filename_hint: inferred artist '...', title '...'
from filename`. Batch manifests support top-level `filename_hints` plus a
per-item override.

# Optional search filters

`--discogs-genre GENRE`, `--discogs-style STYLE`, and `--discogs-year YEAR`
append non-empty `genre=`, `style=`, and `year=` parameters to every
`/database/search` fallback request. Batch manifests accept the same values as
top-level `discogs.genre`, `discogs.style`, and `discogs.year`, with optional
per-item `discogs_genre`, `discogs_style`, and `discogs_year` overrides. These filters
are useful for genre-specific crates and ambiguous common titles. When omitted,
search behavior is unchanged; `year` is passed through to Discogs as supplied
(for example `1992`, or `1990-1995` when supported by the API).

If the query is still artist-less after tags, AcoustID, recognizer evidence,
sibling hints, and filename hints, and no explicit genre filter was supplied,
strong DJ metadata in the raw title/filename (a leading BPM+Camelot prefix or a
club/extended/dub/remix/edit descriptor) first biases the search to
`genre=Electronic`. The unfiltered ladder runs only when that Electronic pass
returns zero candidates. Use is reported as
`discogs: biased artist-less search to genre 'Electronic' based on DJ metadata`.

# Release pinning

`--release-id ID` (or `"discogs_release_id"` on a batch item) skips
`/database/search` and fetches `/releases/{id}` directly — still matching
track/duration and filling only empty fields. Use it after inspecting
`candidates` in a `--dry-run` response.

# Confidence and the unsafe guard

The response's `discogs` object includes `confidence` (0–100),
`confidence_level` (`"high"`/`"medium"`/`"low"`), `source`
(`"discogs"`/`"acoustid+discogs"`/`"acoustid"`/`"recognizer+discogs"`/`"recognizer"`/`"pinned"`), and `candidates`
— the ranked releases considered. Unless `--dry-run` or `--force` is given,
a match with `track: null` (when a title was provided) or
`confidence_level: "low"` fails with `code: "unsafe"` (exit 3) rather than
writing a bad match. A direct `source: "recognizer"` result backed by
confidence >=0.80 and non-empty artist/title is exempt from the `track: null`
part of that guard because there is no Discogs release to match. A confident,
non-conflicting `source: "acoustid"` artist/title hit has the same exemption;
it reports `discogs: no matching release; using acoustid metadata` instead of
becoming unsafe merely because Discogs has no release. Generic rip
titles are capped to low confidence when there is no artist or real AcoustID
title behind them. Independently, any unpinned `source: "discogs"` lookup whose
query still has no artist evidence is capped to low (<=39) with
`title-only Discogs lookup without artist evidence; capping confidence to low`,
so title-only common-title matches are reviewed instead of silently stamped with
a random artist. `--dry-run` always returns the full match, candidates, and
warnings for inspection.

# AcoustID preflight

`--acoustid` runs an optional audio-fingerprint preflight before the Discogs
match: `fpcalc -json FILE` (Chromaprint; install it or pass `--fpcalc PATH`),
then `api.acoustid.org/v2/lookup` (<=3 req/s) with recording sources and
durations requested. All recordings on results above `--min-score` (default
0.80) are ranked using linkage `sources`, recording-duration proximity to the
`fpcalc` duration, and agreement with non-placeholder existing/patch artist or
title hints. A confident non-conflicting hit prefers a non-compilation
releasegroup, can pin the Discogs release through the MusicBrainz release's
`url-rels`, or seeds the search with verified artist/title/album/duration
(`source: "acoustid+discogs"`). If the only releasegroup is a compilation,
bloodtag skips that compilation pin and leaves the album out of the Discogs
seed so the original single/album pressing (and year) can be found; the
compilation metadata is retained only as a fallback when Discogs finds
nothing. With no Discogs match at all, empty fields may be filled from
AcoustID metadata (`source: "acoustid"`); a confident non-conflicting direct
fallback carries the non-fatal warning
`discogs: no matching release; using acoustid metadata`. No confident AcoustID
hit falls back to the text search with a warning. `fpcalc` stdout is parsed
before its exit status: valid fingerprint JSON is accepted with a warning even
when Chromaprint exits non-zero after a corrupt tail frame, and audio that
yields no usable fingerprint is a non-fatal AcoustID miss. Only a missing or
unspawnable `fpcalc` binary fails fast. The API key comes from
`--acoustid-key`, `ACOUSTID_API_KEY`, or `"acoustid": { "api_key": ... }` in
a batch manifest.

If distinct recordings attached to the matched fingerprint disagree on both
normalized artist and normalized title -- for example `AC/DC - Big Balls` vs
`Tia Carrere - Ballroom Blitz` -- bloodtag reports
`acoustid: conflicting recordings on fingerprint (...)`, skips the
MusicBrainz-to-Discogs pin, caps confidence low, and the unsafe guard refuses
non-dry-run writes unless `--force` is used. Multiple rows for the same
normalized artist/title are duplicate album/single evidence, not a conflict.

# Secondary recognizer fallback

`--recognizer-cmd CMD` runs `CMD FILE` with a 60 second timeout when AcoustID
is not requested, has no confident match, or is conflicting. Batch manifests
use top-level `"recognizer": { "cmd": "...", "args": [...] }` so an
interpreter and script can be supplied; per-item `"recognizer": false` opts
out. The recognizer's stdout contract is a JSON object such as:

```json
{
  "artist": "Sadhana Sargam",
  "title": "Saat Samundar Paar, Pt. 1",
  "album": "Vishwatma",
  "genre": "Bollywood",
  "year": "1991",
  "date": "1991",
  "confidence": 0.95
}
```

All fields are optional. `date` may be `YYYY` or `YYYY-MM-DD`; a four-digit
`year` is derived from `date` when needed, `date` is set to a valid year-only
value, and zero placeholders (`"0"`/`"0000"`) or malformed years are ignored.
Empty/missing artist+title, invalid JSON, launch failure, or non-zero exit is
a non-fatal no-match warning. A successful hit takes precedence over
missing/conflicting AcoustID evidence, seeds the Discogs search (`source:
"recognizer+discogs"`), or fills empty/placeholder artist/title/album/
genre/date/year fields directly when Discogs finds nothing (`source:
"recognizer"`). With a Discogs release match, Discogs genre/date/year win
when present and recognizer values fill those fields only when Discogs omits
them. A high-confidence (>=0.80) hit with artist and title is not unsafe
merely because Discogs has no release; it emits the non-fatal warning
`discogs: no matching release; using recognizer metadata`. When Discogs does
match the track, high-confidence recognizer evidence boosts confidence even
if multi-artist credit strings are formatted differently.

# Rate limit

API calls are spaced at least `interval_ms` apart (default 1100 ms, under
Discogs' 60 req/min). A successful file usually costs one search plus up to
five release fetches; fallback passes can add rate-gated searches and release
fetches. Do not parallelize or shorten the interval for bulk runs -- batch
items with `"discogs": true` are the supported bulk path. See
[Discogs backfill](../playbooks/discogs-backfill.md).
