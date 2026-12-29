---
name: bloodtag
description: Inspect, scan, validate, patch, and Discogs-backfill metadata on MP3 (ID3v2.2/v2.3/v2.4), FLAC (Vorbis comments), and M4A/MP4 audio (ISO BMFF iTunes ilst atoms) files using the bloodtag CLI in this repository. Use when a user asks to read, inventory, fix, normalize, batch-edit, or backfill tags on audio files.
---

# bloodtag

`bloodtag` is a Windows CLI (written in Blood) for AI agents to inspect, validate,
and edit metadata on MP3, FLAC, and M4A/MP4 audio files. Every command prints exactly one JSON
object on stdout; diagnostics go to stderr. Exit codes: `0` ok, `1`
operational/IO, `2` bad JSON/request, `3` unsupported/unsafe, `4`
post-write verification failed.

## Build / locate the binary

The repo builds `bloodtag.exe` at the package root (`blood build`, needs
`BLOOD_CC=%LOCALAPPDATA%\llvm\clang+llvm-21.1.8-x86_64-pc-windows-msvc\bin\clang.exe`
on this machine). If a stale exe exists, rebuild before relying on new flags.
Invoke it as `./bloodtag.exe` from the repo root or by absolute path.

## Commands

```
bloodtag get FILE
bloodtag validate FILE
bloodtag scan DIR [--no-recursive] [--all-audio] [--missing-only]
                  [--csv FILE] [--jsonl FILE] [--limit N] [--progress]
bloodtag set FILE [--dry-run] [--force] [--no-backup]
bloodtag batch MANIFEST [--dry-run equivalent via manifest flags]
bloodtag discogs FILE [--token T] [--interval-ms N] [--release-id ID]
                     [--acoustid] [--acoustid-key K] [--fpcalc PATH] [--min-score F]
                     [--recognizer-cmd CMD] [--sibling-hints] [--sibling-dir DIR] [--sibling-index JSONL]
                     [--filename-hints] [--discogs-genre GENRE] [--discogs-style STYLE] [--discogs-year YEAR]
                     [--dry-run] [--force] [--no-backup]
```

- `get` / `validate` — parse and report canonical `fields`, `pictures` (metadata
  only, never bytes), `raw` frame/block summary, `unsupported`, `warnings`,
  `format`, `version`, `id3v1`. `validate` is the preflight check.
- `scan` — recursively inventories `.mp3`/`.flac`/`.m4a` in one process using positioned metadata reads; optionally streams CSV/JSONL rows and summarizes missing artist/title/year/genre plus parse errors.
- `set` — reads a **patch JSON object from stdin**, applies it, backs up,
  writes atomically, re-parses and verifies, returns the resulting metadata.
- `batch` — reads a manifest JSON file; every operation is validated in memory
  before any write (all-or-nothing at validation stage).
- `discogs` — searches the Discogs API for the file's release and fills
  **empty** fields only; see "Discogs backfill" below.

## Directory inventory / backfill discovery

Use `scan` before large batch jobs instead of spawning `get` per file:

```sh
bloodtag scan E:\Music --csv library.csv --jsonl library.jsonl --progress
bloodtag scan E:\Music --missing-only --csv missing.csv
```

- Recursive by default; `--no-recursive` inspects only immediate children. Skips
  `$RECYCLE.BIN`, `System Volume Information`, `found.000`, and `.git`.
- `--all-audio` includes `.wav`, `.aif`, `.aiff`, `.wma`, `.ogg`, `.opus`,
  and `.aac` as unsupported rows/counters (`.m4a` is supported by default).
- `--missing-only` writes only successfully parsed rows missing artist, title,
  year, or genre (`Other`/`Unknown`/`None`/URL spam genres count as missing).
- `--limit N` samples the first N candidates. `--progress` writes only to stderr.
- A completed scan exits 0 even with corrupt/unsupported files; inspect
  `failed`, `errors`, `missing`, and `formats` in the stdout summary. CSV is
  UTF-8 BOM + RFC 4180 escaping; JSONL is one compact success/error object per
  scanned file. Rows stream incrementally.

## Patch object (stdin for `set`, `patch` in batch items)

```json
{
  "title": "New Title", "artist": "Artist", "album": "Album",
  "album_artist": "Album Artist", "composer": "Composer",
  "comment": "Comment", "genre": "Rock",
  "track_number": 3, "track_total": 12,
  "disc_number": 1, "disc_total": 2,
  "date": "2024-05-01", "year": "2024", "lyrics": "...",
  "pictures": [ { "type": 3, "mime_type": "image/png", "description": "cover",
                   "data_base64": "..." } ],
  "clear": ["comment", "pictures"]
}
```

- Omitted fields are unchanged; JSON `null` == omitted — use `clear` to delete.
- Unknown fields are rejected. `pictures` replaces the whole list; each entry
  needs exactly one of `data_base64` or `path` and an `image/*` `mime_type`.
  M4A `covr` accepts only JPEG/PNG and cannot store picture descriptions or
  non-front-cover types; those are normalized to front-cover/empty.
- `date`/`year` are kept consistent automatically. Placeholder zero values
  (`"0"`, `"0000"`) are treated as unset; `year` is populated only for a valid
  four-digit non-zero year so it roundtrips through `TDRC`/ID3v1.

## Batch manifest

```json
{
  "operations": [
    { "file": "a.mp3", "patch": { "title": "A" } },
    { "file": "b.flac", "patch": {}, "discogs": true,
      "discogs_release_id": 12345, "acoustid": true, "recognizer": true,
      "sibling_hints": true, "filename_hints": true, "discogs_genre": "House",
      "discogs_style": "Deep House", "discogs_year": "1994" }
  ],
  "dry_run": false, "force": false, "no_backup": false,
  "sibling_hints": false,
  "sibling_dirs": ["reference-library"],
  "sibling_index": ["E:/music/library-scan.jsonl"],
  "filename_hints": false,
  "discogs": { "token": "...", "interval_ms": 1100,
               "genre": "Electronic", "style": "Techno", "year": "1992" },
  "acoustid": { "api_key": "...", "fpcalc": "fpcalc", "min_score": 0.8 },
  "recognizer": { "cmd": "python", "args": ["tools/shazam_recognizer.py"] }
}
```

- `"discogs": true` on an item runs a Discogs lookup during validation; fields it
  fills that are empty are applied *before* the explicit `patch` (patch wins).
- `"discogs_release_id"` pins the lookup to one release (skips search);
  `"acoustid": true` runs the AcoustID preflight for that item. Top-level or
  per-item `"sibling_hints": true` opts into cautious sibling artist inference
  for artistless Discogs items (off by default; per-item values override the
  top-level default). Top-level `"sibling_dirs"` adds recursively scanned
  external reference roots, indexed once per batch run. Top-level
  `"sibling_index"` loads `scan --jsonl` library exports as a lower sibling tier,
  enables sibling hints by default, and never opens indexed audio files.
  Top-level or per-item
  `"filename_hints": true` opts into the lower-priority filename fallback.
- `discogs.token` falls back to the `DISCOGS_TOKEN` env var; `interval_ms`
  defaults to 1100. Optional `discogs.genre`/`style`/`year` are crate-level
  search filters applied to every Discogs search pass; per-item `discogs_genre`,
  `discogs_style`, and `discogs_year` values override them. `acoustid.api_key`
  falls back to `ACOUSTID_API_KEY`; `acoustid.min_score` defaults to 0.80.
- Top-level `recognizer.cmd` runs `<cmd> [args...] <FILE>` (60s timeout) as a
  secondary recognizer. It is enabled by default when configured and AcoustID
  is absent, misses, or conflicts; per-item `"recognizer": false` opts out.

## Discogs backfill

`bloodtag discogs FILE` (and `"discogs": true` batch items) look up the release
on Discogs and fill empty canonical fields. Placeholder values count as empty:
artist `"Unknown"`/`"Unknown Artist"`/`"Unknown Artists"` (case-insensitive),
genre `"Other"`/`"Unknown"`/`"None"` (case-insensitive), genre/album values
containing URL/domain spam (`www.`, `http://`, `https://`, or common TLDs such
as `.com`/`.net`/`.org`), zero date/year `"0"`/`"0000"`, generic CD-rip titles
such as `Track 08` or `audiotrack 17`, and any title still ending in `.mp3`,
`.flac`, or `.m4a`:

- Search: `album_artist`/`artist` + `album`, else `artist` + `track` (title).
  Candidate discovery is a rate-gated fallback ladder for vinyl/12-inch singles:
  strip trailing mix/version parentheses in the structured search title (but
  keep the full title for tracklist scoring); if needed — including when an
  unofficial scene/Beatport pack `album` makes the album-constrained pass weak —
  retry albumless `artist + track=<base title>` and
  `release_title=<base title>` searches; then free-text `q=` with and without
  the mix descriptor. Stop once a pass has a real track match with
  non-low confidence. Search hits are scored on artist alignment (including
  token containment for credit variants), then the top candidates (up to 5 per
  pass) are fetched and re-scored on artist match, tracklist match (exact
  title + mix descriptor > base title > no match), and audio-duration
  proximity. Earliest year is a tiebreak among verified matches; tied score and
  year use the smaller `duration_diff_s`.
- DJ/ripper cleanup before search and track matching strips leading BPM +
  Camelot prefixes (`150 - 3A -`, `130 5A`), numeric/vinyl positions
  (`031_`, `208 -`, `08-`, `A1 -`, `B02-`), `.mp3`/`.flac`/`.m4a` suffixes, duplicate
  `(1)` markers, `(unknown mix)`, domain tags such as `(0daymusic.org)`, bare
  trailing URL/domain spam such as ` www.0dayrelease.com` or `.0dayrelease.com`,
  and bracketed ripper stamps. Musical descriptors such as `(Extended Mix)`,
  `(Vocal Version)`, `(Club Mix)`, and `(Fly Version)` are preserved for mix
  scoring. This is internal search normalization only: a non-placeholder title
  tag is not overwritten merely because it contained DJ noise.
- `--discogs-genre`, `--discogs-style`, and `--discogs-year` append non-empty
  `genre=`/`style=`/`year=` parameters to every `/database/search` fallback
  request. Batch uses top-level `discogs.genre`/`style`/`year` plus optional
  per-item `discogs_genre`/`discogs_style`/`discogs_year` overrides; omitting them
  keeps searches unfiltered. Pass `year` through as supplied (for example
  `1992`, or `1990-1995` when supported by Discogs).
  Artist-less files with BPM+Camelot or club-mix filename/title evidence try
  `genre=Electronic` first when no explicit genre filter is configured; unpinned
  artist-less `source: "discogs"` matches are capped low/unsafe rather than
  silently writing a guessed artist.
- Matching is punctuation-insensitive (`"Damn It"` ≈ `"Damn' It"`), preserves
  mix descriptors (`(Fly Version)`), strips ` (N)` artist suffixes, and only
  writes `disc_number`/`disc_total` on multi-disc releases. ID3 numeric genre
  references in `TCON` (`(31)`, `(17)Rock`) are decoded through the standard
  ID3v1/Winamp table; an explicit trailing refinement wins.
- Generic `Track NN`/`audiotrack NN` titles are unsafe evidence by themselves:
  with no artist and no real AcoustID title, confidence is capped low so the
  match cannot auto-write. With a real AcoustID title, use that title for the
  tracklist match and backfill instead of the placeholder.
- **Sibling hints:** `--sibling-hints` / batch `"sibling_hints": true` is off
  by default. When a file still has no artist after tags/patch and stronger
  AcoustID/recognizer evidence, bloodtag derives the normalized base title
  from the real title tag or filename, scans only sibling `.mp3`/`.flac`/`.m4a`
  filenames with the same base title, and reads tags only from those matches.
  It excludes short/generic titles, requires normalized artist consensus
  across tagged matches, and requires agreement with any explicit `Artist - Title`
  prefix in the target filename (the cover-song guard). The unanimous artist
  and filename title+mix only seed normal Discogs verification/scoring; they
  are not blindly copied. Responses carry a non-fatal `sibling_hint:` warning
  naming the source sibling, or a conflict warning when inference is aborted.
- **Cross-directory/index siblings:** repeatable `--sibling-dir DIR` implies
  `--sibling-hints`; batch `"sibling_dirs": [...]` supplies the same external
  roots. Repeatable `--sibling-index JSONL` / batch `"sibling_index": [...]`
  loads `bloodtag scan --jsonl` exports as tier 3 using only stored tag metadata
  (never opening indexed audio). The parent directory is tier 1, recursive
  directories tier 2, and index rows tier 3; all tiers use the same consensus,
  target-self-exclusion, and cover-song guards. Index hits warn with
  `sibling_hint: inferred artist '...' from index '...'`.
- **Filename hints:** `--filename-hints` / batch `"filename_hints": true` is a
  strictly last-resort opt-in. It parses `Artist - Title` filenames using the
  DJ/scene cleanup pipeline, preserves musical mix descriptors, skips generic,
  very short, Camelot-key, and domain-shaped filenames, and fills only artist
  and/or title evidence still empty after tags/patch, confident AcoustID,
  recognizer, and sibling hints. Filename evidence always goes through normal
  Discogs verification/confidence and the unsafe guard; use is reported in a
  non-fatal `filename_hint:` warning.
- **Release pinning:** `--release-id ID` / `"discogs_release_id"` fetches
  `/releases/{id}` directly — use it to pick a lower-ranked `candidates` entry.
- **Confidence guard:** unless `--dry-run`/`--force`, `track: null` (with a
  known title) or `confidence_level: "low"` fails `unsafe` (exit 3). A direct
  `source: "recognizer"` result with confidence >=0.80 and artist+title is
  exempt from the `track: null` guard because there is no Discogs release. A
  confident non-conflicting `source: "acoustid"` artist/title hit has the same
  exemption and reports `discogs: no matching release; using acoustid metadata`.
- **AcoustID:** `--acoustid` (+ `--acoustid-key`/`--fpcalc`/`--min-score`, or
  manifest `"acoustid"`) fingerprints the audio via `fpcalc` (stdout is parsed
  before the exit status: valid fingerprint JSON is kept with a warning when
  Chromaprint exits non-zero after a corrupt tail frame, while no usable
  fingerprint is a non-fatal AcoustID miss; only a missing/unspawnable binary
  fails fast), queries api.acoustid.org with recording `sources`/`duration`,
  ranks all recordings
  above threshold using linkage count, duration proximity, and existing/patch
  artist/title agreement, and can pin/seed the Discogs match
  (`source: "acoustid+discogs"`) or fill fields directly (`"acoustid"`).
  Non-compilation releasegroups are preferred. If only a compilation is linked,
  its MusicBrainz pin and album are not used to seed Discogs (so the original
  single/album year can win); compilation metadata is only a no-Discogs-hit
  fallback. If linked recordings disagree on both normalized artist and title
  (a poisoned cluster such as `AC/DC - Big Balls` vs
  `Tia Carrere - Ballroom Blitz`), the warning names the conflicting pairs,
  the MusicBrainz pin is skipped, confidence is capped low, and non-dry-run
  writes hit the normal `unsafe` exit-3 guard unless `--force` is used.
- **Secondary recognizer:** `--recognizer-cmd CMD` or batch top-level
  `"recognizer"` runs a user-supplied recognizer when AcoustID is absent,
  misses, or conflicts. Stdout must be JSON like
  `{ "artist": "Sadhana Sargam", "title": "Saat Samundar Paar, Pt. 1", "album": "Vishwatma", "genre": "Bollywood", "year": "1991", "date": "1991", "confidence": 0.95 }`
  (all fields optional). `YYYY-MM-DD` dates supply the four-digit `year`; a
  valid year-only value also becomes `date`; `"0"`/`"0000"` and malformed
  years are ignored. Empty artist+title, invalid JSON, launch failure, or
  non-zero exit is a non-fatal no-match warning. A hit takes precedence over
  missing/conflicting AcoustID evidence and yields `source`:
  `"recognizer+discogs"` or `"recognizer"`. Discogs genre/date/year win when
  present; recognizer genre/date/year fill them when Discogs omits them or
  has no release. A >=0.80-confidence artist/title hit is not unsafe merely
  because Discogs has no release, and high-confidence recognizer evidence
  boosts a matched `recognizer+discogs` track even when multi-artist credit
  strings differ.
- Fills: `title` (matched tracklist title, falling back to AcoustID when no
  tracklist row matches), `artist`, `album_artist`, `album`, `date`/`year`
  (from `released`), `genre` (from `styles`, fallback `genres`), `comment`
  (first label catno), `track_number`/`track_total`/`disc_number`/`disc_total`
  (matched tracklist position by normalized title).
- **Rate limit:** API calls are spaced ≥ `interval_ms` (default 1100 ms) apart —
  do not parallelize or shorten this for bulk runs; Discogs allows 60 req/min.
  A successful file usually costs one search plus up to five release fetches;
  fallback passes can add rate-gated searches/fetches.
- **Auth:** `--token`, manifest `discogs.token`, or `DISCOGS_TOKEN`. If the user
  hasn't supplied a token, ask for one (Discogs → Settings → Developers →
  generate a personal access token) rather than guessing.
- Response `discogs` object reports `release_id`, `title`, `artists`,
  `released`, `uri`, matched `track`/`track_position`, `filled` (fields
  actually set), `confidence`/`confidence_level`, `source`, and `candidates`
  (ranked releases considered). `filled: []` means the lookup matched but
  nothing was empty.

## Plugging in a recognizer script

Batch manifests can supply interpreter arguments. Example using `shazamio`:

```json
"recognizer": { "cmd": "python", "args": ["tools/shazam_recognizer.py"] }
```

```python
# tools/shazam_recognizer.py
import asyncio, json, sys
from shazamio import Shazam

async def main():
    async with Shazam() as shazam:
        result = await shazam.recognize(sys.argv[1])
    track = result.track
    if track is None:
        print("{}")
    else:
        print(json.dumps({
            "artist": track.subtitle or "",
            "title": track.title or "",
            "album": "",
            # Optional contract fields; fill them when the recognizer API provides them.
            "genre": "",
            "year": "",
            "date": "",
        }))

asyncio.run(main())
```

The CLI form `--recognizer-cmd CMD` appends only the audio file path, so use a
self-contained executable/wrapper there; use batch `args` for an interpreter.

## Recommended agent workflow

1. For library-scale work, start with `bloodtag scan DIR --csv inventory.csv --jsonl inventory.jsonl` and use `written_rows`/`missing`/`errors` to build a backfill list. For one file, `bloodtag validate FILE` (or `get`) inspects current tags and warnings.
2. For Discogs backfill: `bloodtag discogs FILE --dry-run` first; check the
   `discogs` match block (right release? `confidence_level`? sensible
   `filled` list? better `candidates` entry to pin via `--release-id`?)
   before writing. For files with missing/ambiguous tags, try `--acoustid`.
3. To write: same command without `--dry-run`. Backups are automatic
   (`<file>.bloodtag-backup`); use `--force`/`--no-backup` only if asked.
4. For bulk work, generate a batch manifest and run `bloodtag batch
   manifest.json` — always `"dry_run": true` first on a sample.
5. Check `ok`/`error.code` in the JSON; do not scrape stderr. On `verify_failed`
   (exit 4) the file was written but failed re-parse — inspect before retrying.

## Safety semantics (do not bypass)

- Default writes create a sibling backup, then atomic-rename the target.
- MP3 audio bytes, ID3v1 trailer, and unknown v2.3/v2.4 frames are preserved
  byte-for-byte; FLAC non-comment blocks are preserved. ID3v2.2 is read and
  upgraded on write: unmappable three-character frames are listed in
  `unsupported`, dropped rather than emitted corruptly, and warned about.
- MP3 detection/duration parsing scan past up to 64 KiB of leading zero
  padding before an `ID3` header or valid MPEG frame sync. All-zero files and
  non-MP3 text inputs still error `unsupported`.
- ID3v2 unsynchronisation is supported: tag-level for v2.2/v2.3 and per-frame
  (including data-length indicators) for v2.4. Rewrites emit clean
  non-unsynchronised ID3v2.4.
- M4A/MP4 iTunes `ilst` atoms are supported for the same canonical fields.
  `mdat` audio and unknown `ilst` atoms are preserved. Faststart rewrites
  resize adjacent `free` padding or shift every `stco`/`co64` chunk offset by
  the exact `mdat` movement. DRM (`M4P` or `sinf`/`drms`/`drmi`) errors
  `unsupported` with exit 3.
- Rejected rather than rewritten: ID3v2 extended headers,
  compressed/encrypted/grouped frames. DRM-protected M4A and
  non-MP3/FLAC/M4A inputs error `unsupported`.
- Output MP3 tags normalize to ID3v2.4 UTF-8 (including v2.2/v2.3 upgrades;
  v2.2 `PIC` becomes APIC with `image/jpeg`/`image/png` MIME types). M4A output
  writes UTF-8 `\xA9gen` instead of legacy numeric `gnre`; cover art is JPEG/PNG `covr`.

## Repo layout

`main.blood` CLI/batch pipeline · `scan.blood` directory inventory/CSV/JSONL · `discogs.blood` Discogs client + scoring ·
`siblings.blood` filename-first sibling inference/indexes and filename hints ·
`acoustid.blood` fpcalc/AcoustID ranking/conflict detection/MusicBrainz preflight ·
`recognizer.blood` external recognizer process hook ·
`model.blood` types, `mp3.blood` ID3v2.2/v2.3/v2.4 parser/upgrader, `flac.blood` parser,
`m4a.blood` ISO BMFF/iTunes `ilst` parser and chunk-offset-safe writer, `tags.blood` patch
logic, `bloodtag_tests.blood` tests, `schemas/` JSON Schemas for the contract.
