# bloodtag

`bloodtag` is a Windows command-line tool, written in [Blood](https://blood-lang.org/), for AI agents to inspect, validate, and edit metadata on MP3 (ID3v2.2/v2.3/v2.4), FLAC (Vorbis comments + picture blocks), and M4A/MP4 audio (ISO BMFF iTunes `ilst` atoms) files. All commands read requests from stdin / a manifest file and emit one JSON object on stdout; diagnostics go to stderr.

## Build

Requires the Blood compiler (developed against `blood` 0.0.24, Windows x86_64) plus Clang 16+ and MSVC/Windows SDK libraries for linking.

```sh
blood build          # produces bloodtag.exe
```

If `clang.exe` is not on `PATH`, point Blood at it:

```sh
BLOOD_CC="C:\path\to\llvm\bin\clang.exe" blood build
```

`blood check`, `blood lint`, and `blood test --engine vm` also work; the VM engine runs most unit tests without a C toolchain. The `dg_lookup` tests stub host HTTP services, so they are refused on the VM — run the full suite with `BLOOD_CC=<clang> blood test`. Run `bloodtag --help` for the CLI usage summary.

## Usage

```
bloodtag get FILE
bloodtag validate FILE
bloodtag scan DIR [--no-recursive] [--all-audio] [--missing-only]
                  [--csv FILE] [--jsonl FILE] [--limit N] [--progress]
bloodtag set FILE [--dry-run] [--force] [--no-backup]
bloodtag batch MANIFEST
bloodtag discogs FILE [--token T] [--interval-ms N] [--release-id ID]
                     [--acoustid] [--acoustid-key K] [--fpcalc PATH] [--min-score F]
                     [--recognizer-cmd CMD] [--sibling-hints] [--sibling-dir DIR] [--sibling-index JSONL]
                     [--filename-hints] [--discogs-genre GENRE] [--discogs-style STYLE] [--discogs-year YEAR]
                     [--dry-run] [--force] [--no-backup]
```

- `get` — parse the file and return canonical fields, raw metadata summary, unsupported frames/fields, warnings, format/version, and ID3v1 presence.
- `validate` — same parse/validation as `get` without modifying anything; intended as an agent preflight check.
- `scan` - recursively inventory a directory tree in one process, stream optional CSV/JSONL rows, and return aggregate format/missing/error counts.
- `set` — read a JSON patch object from stdin, apply it, write safely, re-parse and verify, and return the resulting metadata.
- `batch` — read a manifest JSON file describing multiple `set` operations; all operations are validated before any write.
- `discogs` � look the file up on the Discogs API, score candidate releases, and fill *empty* canonical fields from the best match (see below). Optional `--acoustid` runs an `fpcalc`/AcoustID fingerprint preflight first; `--recognizer-cmd` adds a secondary audio-recognizer fallback; `--sibling-hints` can cautiously infer a missing artist from same-title tagged siblings (`--sibling-dir` adds recursive reference roots; `--sibling-index` reuses a `scan --jsonl` library export); `--filename-hints` is an even lower-priority opt-in `Artist - Title` filename seed; `--discogs-genre`/`--discogs-style`/`--discogs-year` narrow searches for genre-specific crates; `--release-id` pins a release directly.

External Python recognizer plugins for Shazam, YouTube Topic/Content ID metadata, and a hybrid fallback chain are documented in [recognizers/README.md](recognizers/README.md).

## Directory scanning

`bloodtag scan DIR` inventories `.mp3`, `.flac`, and `.m4a` files (case-insensitive) without spawning per-file processes. It uses the same positioned metadata reads as `get`/`validate`, so large audio files are not loaded merely because their total size exceeds 512 MiB; only metadata header/block bytes are bounded (at most 64 MiB of ID3v2/FLAC metadata or `ftyp`/`moov` data). M4A `mdat` audio payloads are skipped by offset.

```sh
bloodtag scan E:\Music --csv library.csv --jsonl library.jsonl --progress
bloodtag scan E:\Music --missing-only --csv missing.csv
bloodtag scan E:\Music --all-audio --limit 1000
```

- `--no-recursive` inspects only immediate children.
- `--all-audio` also inventories `.wav`, `.aif`, `.aiff`, `.wma`, `.ogg`, `.opus`, and `.aac` as unsupported-container rows.
- `--missing-only` writes inventory rows only for successfully parsed files missing artist, title, year, or genre. Placeholder/spam genres such as `Other`, `Unknown`, `None`, and URL/domain values count as missing. Per-file failures are excluded from the inventory files but remain in summary counters.
- `--limit N` stops after N candidate audio files, useful for sampling.
- `--progress` writes periodic progress to stderr. Stdout remains exactly one JSON object.

The scan exits 0 after a completed tree scan even when individual files are corrupt or unsupported; those failures are aggregated in `failed` and `errors`. Bad arguments exit 2. An unreadable root or unwritable `--csv`/`--jsonl` destination exits 1.

Summary shape:

```json
{
  "ok": true, "command": "scan", "root": "E:\\Music",
  "total_files": 52492, "scanned_ok": 49377, "failed": 3115,
  "written_rows": 49377,
  "formats": [{ "format": "mp3", "version": "2.3", "count": 37221 }],
  "missing": { "artist": 2087, "title": 1860, "both_artist_title": 1696,
               "genre": 4020, "placeholder_genre": 1720, "year": 7862 },
  "errors": [{ "code": "unsupported", "message": "...", "count": 979 }],
  "csv": "library.csv", "jsonl": "library.jsonl"
}
```

CSV output is UTF-8 with a BOM for Excel and uses RFC 4180 quoting. Columns are:

```text
full_path,rel_path,subfolder,filename,ext,size_bytes,ok,format,version,id3v1,artist,title,album,album_artist,composer,genre,year,date,track_number,track_total,disc_number,disc_total,comment,pictures_count,unsupported,warnings,error_code,error_message
```

Rows are appended incrementally rather than buffering the library's tag objects in memory. JSONL output is one compact `TagOk` or error object per scanned file.

## JSON contract

### Patch object (stdin for `set`, `patch` in batch items)

```json
{
  "title": "New Title",
  "artist": "Artist",
  "album": "Album",
  "album_artist": "Album Artist",
  "composer": "Composer",
  "comment": "Comment",
  "genre": "Rock",
  "track_number": 3,
  "track_total": 12,
  "disc_number": 1,
  "disc_total": 2,
  "date": "2024-05-01",
  "year": "2024",
  "lyrics": "...",
  "pictures": [
    { "type": 3, "mime_type": "image/png", "description": "cover",
      "data_base64": "..." },
    { "type": 3, "mime_type": "image/jpeg", "path": "C:\\cover.jpg" }
  ],
  "clear": ["comment", "pictures"]
}
```

- Omitted fields are unchanged. Use `clear` to remove fields (`title`, `artist`, `album`, `album_artist`, `composer`, `comment`, `genre`, `track_number`, `track_total`, `disc_number`, `disc_total`, `date`, `year`, `lyrics`, `pictures`).
- Unknown fields are rejected (`invalid_json`, exit 2). Note: JSON `null` is treated the same as an omitted field — use `clear` to delete values.
- `pictures` replaces the full picture list. Each picture needs exactly one of `data_base64` or `path`, an `image/*` `mime_type`, and optional `type` (0–255, default 3) and `description`.
- `date`/`year` are kept consistent: setting one derives the other when unambiguous. Placeholder zero values (`"0"`, `"0000"`) are treated as unset, and `year` is populated only when a valid four-digit non-zero year is present so it can roundtrip through `TDRC`/ID3v1.

### Batch manifest

```json
{
  "operations": [
    { "file": "a.mp3", "patch": { "title": "A" } },
    { "file": "b.flac", "patch": { "artist": "B" }, "discogs": true,
      "discogs_release_id": 12345, "acoustid": true, "recognizer": true,
      "sibling_hints": true, "filename_hints": true, "discogs_genre": "House",
      "discogs_style": "Deep House", "discogs_year": "1994" }
  ],
  "dry_run": false,
  "force": false,
  "no_backup": false,
  "sibling_hints": false,
  "sibling_dirs": ["reference-library"],
  "sibling_index": ["E:/music/library-scan.jsonl"],
  "filename_hints": false,
  "discogs": { "token": "...", "interval_ms": 1100,
               "genre": "Electronic", "style": "Techno", "year": "1992" },
  "acoustid": { "api_key": "...", "fpcalc": "fpcalc", "min_score": 0.8 },
  "recognizer": { "cmd": "python", "args": ["recognizers/hybrid_recognizer.py"] }
}
```

- `discogs: true` on an operation runs a Discogs lookup for that file during the validation phase; fields the lookup fills that are empty in the file's tags are applied *before* the explicit `patch`, so the patch always wins on conflicts.
- `discogs_release_id` pins the lookup to one Discogs release, skipping `/database/search`.
- `acoustid: true` on an operation (together with `discogs: true`) runs the AcoustID preflight for that file before matching.
- `sibling_hints` is off by default. Set it to `true` at the top level as a batch default (or on one operation to override the default) to let a Discogs item with no artist infer a search seed from tagged sibling files whose filenames or scan-index titles share the same normalized base title. Optional top-level `sibling_dirs` adds recursively scanned reference directories; top-level `sibling_index` loads pre-built `bloodtag scan --jsonl` inventories, enables sibling hints by default, and is indexed once per batch run without opening the indexed audio files. The target's own directory is still tried first, then sibling directories, then scan-index entries.
- `filename_hints` is off by default and can be set at the top level or per operation. It is the lowest-priority seed: only `artist`/`title` values still empty or placeholder after tags/patch, AcoustID, recognizer, and sibling evidence are parsed from the filename, then verified through the normal Discogs confidence and unsafe guards.
- `discogs.token` is optional when `DISCOGS_TOKEN` is set in the environment. `discogs.interval_ms` overrides the default 1100 ms minimum spacing between API calls. Optional top-level `discogs.genre`, `discogs.style`, and `discogs.year` narrow every Discogs search pass for the batch; per-item `discogs_genre`, `discogs_style`, and `discogs_year` override them (use an empty override value to disable a top-level filter for one item). Omit them for unfiltered searches.
- `acoustid.api_key` is optional when `ACOUSTID_API_KEY` is set (or `--acoustid-key` on the CLI). `acoustid.fpcalc` overrides the `fpcalc` binary path; `acoustid.min_score` sets the minimum AcoustID score (default 0.80).
- Top-level `recognizer.cmd` configures a secondary recognizer run as `<cmd> [args...] <FILE>` with a 60 second timeout. It is enabled by default for Discogs items when AcoustID is absent, misses, or conflicts; per-item `"recognizer": false` opts out and `"recognizer": true` requests it explicitly.

### Responses

Success:

```json
{
  "ok": true,
  "command": "set",
  "file": "song.mp3",
  "format": "mp3",
  "version": "2.4",
  "id3v1": false,
  "fields": { "title": "...", "artist": "...", "track_number": 3, "...": null },
  "pictures": [{ "kind": 3, "mime_type": "image/png", "description": "cover", "width": 0, "height": 0, "depth": 0, "colors": 0 }],
  "raw": [{ "id": "TIT2", "size": 12 }],
  "unsupported": ["GEOB"],
  "warnings": [],
  "backup": "song.mp3.bloodtag-backup",
  "dry_run": false
}
```

`batch` returns `{ "ok": true, "command": "batch", "results": [ <per-file responses> ], "dry_run": ... }`.

`discogs` (and batch items with `"discogs": true`) add a `discogs` object to the response describing the match:

```json
"discogs": {
  "release_id": 12345,
  "title": "Wish You Were Here",
  "artists": "Pink Floyd",
  "released": "1975-09-12",
  "uri": "https://www.discogs.com/release/12345",
  "track": "Welcome to the Machine",
  "track_position": "A2",
  "filled": ["album", "artist", "track_number"],
  "confidence": 87.0,
  "confidence_level": "high",
  "source": "discogs",
  "candidates": [
    { "release_id": 12345, "title": "Wish You Were Here", "artists": "Pink Floyd",
      "released": "1975-09-12", "uri": "https://www.discogs.com/release/12345",
      "track": "Welcome to the Machine", "track_position": "A2",
      "duration_diff_s": 1.5, "score": 87.0 }
  ]
}
```

`filled` lists the canonical fields the lookup actually set (i.e. ones that were empty). `confidence` is a 0-100 score with `confidence_level` `"high"`/`"medium"`/`"low"`; `source` is `"discogs"`, `"acoustid+discogs"`, `"acoustid"`, `"recognizer+discogs"`, `"recognizer"`, or `"pinned"` (`--release-id` / `discogs_release_id`). `candidates` lists the top-ranked releases considered, best first.

**Low-confidence guard:** unless `--dry-run` or `--force` is given, a match with `track: null` (when a title was provided) or `confidence_level: "low"` fails with `code: "unsafe"` (exit 3) instead of writing. A direct `source: "recognizer"` result backed by confidence >=0.80 and non-empty recognizer artist/title is exempt from the `track: null` part of that guard because there is no Discogs release to match; a confident non-conflicting `source: "acoustid"` hit with artist/title receives the same no-release exemption. Low-confidence, conflicting, or incomplete results remain guarded. `--dry-run` still returns the full match, candidates, and warnings so the best release can be pinned via `--release-id`.

Failure:

```json
{ "ok": false, "command": "set", "file": "song.mp3",
  "error": { "code": "unsupported", "message": "..." } }
```

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Operational/IO failure (`io_error`, `malformed`, `too_large`) |
| 2 | Invalid JSON or request (`invalid_json`, `bad_request`) |
| 3 | Unsupported or unsafe operation (`unsupported`, `unsafe`) |
| 4 | Post-write verification failed (`verify_failed`) |

## Discogs backfill

`bloodtag discogs FILE` searches the [Discogs API](https://www.discogs.com/developers) for the file's release and fills metadata fields that are currently empty. It never overwrites existing values. Placeholder values count as empty for backfill: artist values `"Unknown"`, `"Unknown Artist"`, and `"Unknown Artists"` (case-insensitive), genre values `"Other"`, `"Unknown"`, and `"None"` (case-insensitive), genre/album values containing URL/domain spam (`www.`, `http://`, `https://`, or common TLDs such as `.com`/`.net`/`.org`), zero dates/years (`"0"`, `"0000"`), and generic CD-rip titles such as `Track 08`/`audiotrack 17`, plus any title still ending in `.mp3`, `.flac`, or `.m4a`.

- **Token:** Discogs requires a personal access token. Provide it via `--token`, the `DISCOGS_TOKEN` environment variable, or `discogs.token` in a batch manifest.
- **Search:** uses `album_artist`/`artist` plus `album` when present; otherwise `artist` plus `track` (title). Discovery uses a rate-gated fallback ladder aimed at vinyl/12-inch singles: (1) structured search with trailing mix/version parentheses stripped from the search title while the full title is retained for tracklist scoring, (2) when that pass is weak � including when a scene/Beatport pack name in `album` misses � retry albumless `artist + track=<base title>` and `artist + release_title=<base title>` searches, and (3) free-text `q=` searches with and then without the mix descriptor. The ladder stops as soon as a pass yields a real tracklist match with non-low confidence. `/database/search` hits are scored on artist alignment (exact normalized match beats token containment — an exact `"Fire"` credit outranks `"Earth, Wind & Fire"` releases that contain the track), then the top candidates (up to 5 per pass) are fetched and re-scored on artist match, tracklist match (exact title + mix descriptor > base title > no match), and audio-duration proximity. Earliest year is a tiebreak among verified matches; when score and year also tie, the smaller `duration_diff_s` wins.
- **Normalization:** track matching ignores punctuation (`"Damn It"` matches `"Damn' It"`), preserves mix/version descriptors (`(Fly Version)`, `(Club Mix)`), and Discogs ` (N)` disambiguation suffixes are stripped from artist names. `disc_number`/`disc_total` are only written for multi-disc releases. Numeric ID3 genre references in `TCON` (for example `(31)` or `(17)Rock`) are decoded using the standard ID3v1/Winamp genre table before matching/backfill.
- **DJ/ripper title cleanup:** before constructing search queries and scoring tracklist titles, bloodtag internally strips common DJ filename debris: leading BPM + Camelot prefixes (`150 - 3A - ...`, `130 5A ...`), leading track/vinyl positions (`031_`, `208 - `, `08-`, `A1 - `, `B02-`), trailing `.mp3`/`.flac`/`.m4a` extensions, duplicate copy markers such as `(1)`, `(unknown mix)`/`(unknown)`, domain/ripper tags such as `(0daymusic.org)`, bare trailing URL/domain spam such as ` www.0dayrelease.com` or `.0dayrelease.com`, and bracketed ripper stamps. Musical descriptors such as `(Extended Mix)`, `(Vocal Version)`, `(Club Mix)`, and `(Fly Version)` are preserved for mix-aware track scoring. This cleanup is search-only metadata normalization and does not overwrite a non-placeholder existing `title` tag.
- **Sibling hints:** `--sibling-hints` (or batch `sibling_hints`) is an opt-in pre-search hint for files whose artist is still empty after tags/patch and any AcoustID/recognizer evidence. It derives a normalized base title from the non-placeholder title tag or filename, scans only same-directory `.mp3`/`.flac`/`.m4a` filenames that share that base title, and reads tags only from those filename-matched candidates. All tagged matching siblings must agree after artist normalization; conflicting artists abort with a warning. An explicit `Artist - Title` prefix in the target filename is a cover-song guard: siblings whose tagged artist does not agree with it are rejected. The unanimous sibling artist (and the target's cleaned filename title with its mix descriptor when it has no real title tag) only seeds the normal Discogs search and confidence scoring; it is not copied blindly, and successful inference is reported as a non-fatal `sibling_hint:` warning.
- **Cross-directory and library-index siblings:** repeatable `--sibling-dir DIR` implies `--sibling-hints` and adds recursively scanned external roots; batch uses top-level `"sibling_dirs": [...]`. Repeatable `--sibling-index JSONL` (batch `"sibling_index": [...]`) loads files in the exact `bloodtag scan --jsonl` format as a lower-priority tier. Scan-index rows use only their stored tag metadata (`fields.artist`, `fields.album_artist`, `fields.title`) plus the indexed filename; the indexed audio files are never opened. The immediate parent directory is tier 1, recursive directories tier 2, and scan-index entries tier 3, with a unanimous or conflicting result in an earlier tier stopping the search. Directory tiers open audio only on normalized filename-base matches. All tiers apply the same specific-title, artist-consensus, target-self-exclusion, tagged-title extraction, and cover-song guards. Index hits report `sibling_hint: inferred artist '...' from index '...'`
- **Filename hints:** `--filename-hints` (or batch `filename_hints`, with per-item overrides) is a strictly last-resort opt-in for tagless files. After tags/patch, confident non-conflicting AcoustID, recognizer evidence, and sibling hints, the normalized filename parser can split `Artist - Title` while removing DJ/scene noise such as underscores, track/vinyl/BPM/Camelot prefixes, scene suffixes, and domain spam. Titles under four non-space characters, placeholders such as `Track 08`/`Intro`/`Outro`, bare Camelot keys, and domain-shaped names are skipped. The candidate only fills still-empty `artist` and/or `title` search evidence and must pass normal Discogs verification/confidence and the unsafe guard; use is reported as a non-fatal `filename_hint:` warning.
- **Optional search filters:** `--discogs-genre GENRE`, `--discogs-style STYLE`, and `--discogs-year YEAR` (or batch `discogs.genre`/`style`/`year`, with per-item `discogs_genre`/`discogs_style`/`discogs_year` overrides) append non-empty `genre=`, `style=`, and `year=` parameters to every `/database/search` fallback request. They are useful when tagging a genre-specific crate or disambiguating common titles. The year string is passed through to Discogs (for example `1992`, or a range such as `1990-1995` when supported by the API). When no explicit genre filter is supplied and an artist-less file has strong DJ metadata (a leading BPM+Camelot prefix or a club/extended/dub/remix/edit descriptor in its raw title or filename), bloodtag first tries the same search with `genre=Electronic`; it falls back to the unfiltered ladder only if that Electronic pass returns no candidates and reports a non-fatal bias warning.
- **Release pinning:** `--release-id ID` (or `"discogs_release_id"` in a batch item) skips the search and fetches `/releases/{id}` directly.
- **Release data:** `title` from the matched tracklist title (falling back to the AcoustID title when no tracklist row matches), `artist`/`album_artist` from release artists, `album` from the release title, `date`/`year` from `released` (falling back to the integer `year`), `genre` from `styles` (or `genres`), `comment` from the first label catno, and `track_number`/`track_total`/`disc_number`/`disc_total` from the matched tracklist position (matched by normalized title over the flat `tracklist`; disc assignment uses `disc-track` positions, vinyl side letters, numeric restarts, and `Disc N`/`CD N` headings, with disc totals derived from audio `formats`).
- **Rate limit:** API calls are spaced at least `interval_ms` apart (default 1100 ms, under Discogs' 60 req/min). A successful lookup usually costs one search plus up to five release fetches; fallback passes can add searches and release fetches, so do not parallelize or shorten the interval for bulk runs.
- **AcoustID preflight:** `--acoustid` (CLI) or `"acoustid": true` + top-level `"acoustid"` options (batch) runs `fpcalc -json FILE` (install Chromaprint's `fpcalc`, or pass `--fpcalc`/`"fpcalc"`), queries `api.acoustid.org` (<=3 req/s) with recording sources/durations requested, and ranks *all* recordings on results above `min_score` (default 0.80). Ranking uses linkage `sources`, closeness of recording duration to the `fpcalc` duration, and agreement with non-placeholder existing/patch artist/title hints. `fpcalc` stdout is always parsed before its exit status: a valid fingerprint is retained with a warning when Chromaprint exits non-zero after decoding a corrupt tail frame, while a run that produces no usable fingerprint is a non-fatal AcoustID miss so recognizer/text fallbacks can proceed; only a missing or unspawnable `fpcalc` binary fails fast. Non-compilation releasegroups are preferred, and a confident non-conflicting hit can resolve a Discogs release pin through the MusicBrainz release's `url-rels`. If only a compilation releasegroup is available, bloodtag skips the compilation pin/album while seeding Discogs so the original single/album year can win; the compilation metadata is kept only as an AcoustID fallback when Discogs finds nothing. With no confident AcoustID hit it falls back to the text search with a warning; with no Discogs match at all it can fill empty fields from AcoustID metadata (`source: "acoustid"`); a confident non-conflicting direct AcoustID fallback carries the non-fatal warning `discogs: no matching release; using acoustid metadata` rather than being unsafe merely because no release matched. Key via `--acoustid-key`, `"api_key"`, or `ACOUSTID_API_KEY`.
- **AcoustID conflict guard:** if recordings attached to the matched fingerprint disagree on both normalized artist and normalized title (for example `AC/DC - Big Balls` versus `Tia Carrere - Ballroom Blitz` in one poisoned cluster), bloodtag emits an `acoustid: conflicting recordings on fingerprint (...)` warning, skips the MusicBrainz-to-Discogs pin, caps confidence to low, and the normal unsafe guard refuses non-dry-run writes unless `--force` is used. `--dry-run` still returns the warning and candidates. Multiple rows for the same normalized artist/title (album and single versions of one song) are not conflicts.
- **Secondary recognizer fallback:** `--recognizer-cmd CMD` (or top-level batch `"recognizer": { "cmd": ..., "args": [...] }`) runs `CMD FILE` / `<cmd> [args...] <FILE>` with a 60 second timeout when AcoustID is not requested, has no confident match, or is conflicting. The command must print a JSON object such as `{ "artist": "Sadhana Sargam", "title": "Saat Samundar Paar, Pt. 1", "album": "Vishwatma", "genre": "Bollywood", "year": "1991", "date": "1991", "confidence": 0.95 }` on stdout; all fields are optional. `date` may be `YYYY` or `YYYY-MM-DD`; a four-digit `year` is derived from `date` when needed, `date` is set to a valid year-only value, and zero placeholders (`"0"`/`"0000"`) or malformed years are ignored. Empty/missing artist+title, invalid JSON, launch failure, or a non-zero exit is a non-fatal no-match warning. A successful hit seeds Discogs instead of the missing/conflicting AcoustID evidence (`source: "recognizer+discogs"`), or fills empty/placeholder artist/title/album/genre/date/year fields directly when Discogs finds nothing (`source: "recognizer"`). With a Discogs release match, Discogs genre/date/year win when present and recognizer values fill those fields only when Discogs omits them. A high-confidence (>=0.80) recognizer hit with artist and title is not unsafe merely because Discogs has no release; it carries the non-fatal warning `discogs: no matching release; using recognizer metadata`. When Discogs does match the track, that high-confidence recognizer evidence also boosts confidence even if multi-artist credit strings are formatted differently.
- **Generic rip titles and artist-less text matches:** a bare `Track NN`/`audiotrack NN` title is not trusted as a confident text match when no artist or real AcoustID title is available; confidence is capped to low and the write is unsafe by default. More generally, an unpinned `source: "discogs"` match with no artist evidence in the query is capped to low (<=39) with `title-only Discogs lookup without artist evidence; capping confidence to low`, so common titles cannot silently acquire a random artist. Tags, AcoustID/recognizer evidence, sibling hints, or filename artist evidence avoid that cap. When AcoustID or the secondary recognizer provides a real title, that title is used for the Discogs tracklist match and can replace the placeholder title.
- **Safety:** writes go through the same backup/verify pipeline as `set`; `--dry-run` shows the planned patch, match, and candidates without writing.

## Safety semantics

- Default `set`/`batch` mode creates a sibling backup `<file>.bloodtag-backup` (then `-1`, `-2`, … if it exists) via file copy, then replaces the target through a sibling temp file + atomic rename (`std.sys.Fs.write_atomic`).
- `--dry-run` validates and returns the planned result without writing.
- `--force` or `--no-backup` skips backup creation. `--force` still validates syntax and fields.
- After every write the file is re-parsed and the requested canonical fields plus preserved metadata are verified; mismatch exits 4.
- MP3 detection and duration parsing scan past up to 64 KiB of leading zero padding before an `ID3` header or a valid MPEG frame sync; all-zero files and non-MP3 text inputs remain `unsupported`.
- MP3 audio bytes, ID3v1 trailer, and unrecognized ID3v2.3/v2.4 frames are preserved byte-for-byte. ID3v1 is synchronized only when already present; it is never created. ID3v2.2 input is read and upgraded on write; unmappable three-character v2.2 frames are listed in `unsupported`, dropped rather than written corruptly into v2.4, and reported with a warning.
- ID3v2 unsynchronisation is decoded on input: tag-level unsynchronisation for v2.2/v2.3 and per-frame unsynchronisation/data-length indicators for v2.4. Rewrites emit clean, non-unsynchronised ID3v2.4.
- FLAC `STREAMINFO`, padding, seektable, application, cuesheet, and reserved blocks are preserved; Vorbis comment and picture blocks are rewritten.
- M4A/MP4 `mdat` audio bytes and unrelated top-level boxes are preserved byte-for-byte. Canonical iTunes `ilst` atoms are rewritten inside `moov`/`udta`/`meta`; unknown `ilst` atoms are preserved. In faststart files (`moov` before `mdat`), adjacent `free` padding is resized when possible; otherwise every `stco`/`co64` chunk offset is shifted by the exact `mdat` displacement. DRM-protected files (`M4P` or `sinf`/`drms`/`drmi` sample entries) are rejected as unsupported.
- Rejected rather than silently rewritten: ID3v2 extended headers, frame compression/encryption/grouping, DRM-protected M4A/MP4, and non-FLAC/non-MP3/non-M4A inputs. ID3v1-only files are editable (a new ID3v2.4 tag is prepended).

## Limitations

- Output tags are normalized to ID3v2.4 for MP3 (v2.2/v2.3 input is read and rewritten as v2.4 UTF-8). ID3v2.2 `PIC` frames are converted to APIC (`JPG`/`PNG` image formats become MIME types). M4A output uses UTF-8 `\xA9gen` rather than legacy numeric `gnre`; cover art must be JPEG or PNG.
- Read-only `get`/`validate`/`scan` inspection is positioned and is not limited by total audio-file size; metadata reads are capped at 64 MiB. Mutation paths (`set`, `batch`, `discogs`) still buffer whole files and retain the 512 MiB input cap.
- Batch is all-or-nothing at the *validation* stage: every operation is parsed, patched, serialized, and verified in memory before any write. If an OS-level write fails mid-batch, earlier files may already be replaced; the error response identifies the failing file and per-file backups remain available for recovery.
- Picture image bytes are accepted but never emitted in responses (metadata only).
- `validate` checks parseability and canonical consistency; it does not prove writability.

## Layout

- `main.blood` — CLI dispatch, JSON envelopes, safe-write pipeline, batch orchestration
- `scan.blood` - recursive directory inventory, filtering, streaming CSV/JSONL writers, aggregate scan counters
- `discogs.blood` — Discogs API client, rate gate, candidate scoring/ranking, release matching, empty-field patch building
- `acoustid.blood` — fpcalc fingerprinting, AcoustID recording ranking/conflict detection, MusicBrainz-to-Discogs release resolution
- `recognizer.blood` — pluggable external recognizer process hook and stdout JSON parsing
- `model.blood` — canonical fields, patch/manifest/response types, error codes
- `bin.blood` — endian/synchsafe/UTF-8/Latin-1 primitives
- `mp3.blood` — ID3v2 parse/write, ID3v1 sync
- `flac.blood` — FLAC block chain, Vorbis comments, picture blocks
- `m4a.blood` - ISO BMFF box walking, iTunes `ilst` parse/write, `mvhd` duration, `stco`/`co64` maintenance
- `tags.blood` — canonical mapping and patch application
- `bloodtag_tests.blood` — unit tests (`blood test --engine vm`)
- `recognizers/` - optional Python Shazam/YouTube/hybrid recognizer plugins and documentation
- `schemas/` — JSON Schema documents for agent contracts
- `okf/` — OKF v0.3 knowledge bundle for agent consumers (commands, contract, internals, playbooks)
- `.devin/skills/bloodtag/` — agent skill describing bloodtag usage
