# bloodtag

`bloodtag` is a Windows command-line tool, written in [Blood](https://blood-lang.org/), for AI agents to inspect, validate, and edit metadata on MP3 (ID3v2.3/v2.4) and FLAC (Vorbis comments + picture blocks) files. All commands read requests from stdin / a manifest file and emit one JSON object on stdout; diagnostics go to stderr.

## Build

Requires the Blood compiler (developed against `blood` 0.0.24, Windows x86_64) plus Clang 16+ and MSVC/Windows SDK libraries for linking.

```sh
blood build          # produces bloodtag.exe
```

If `clang.exe` is not on `PATH`, point Blood at it:

```sh
BLOOD_CC="C:\path\to\llvm\bin\clang.exe" blood build
```

`blood check`, `blood lint`, and `blood test --engine vm` also work; the VM engine runs the unit tests without a C toolchain.

## Usage

```
bloodtag get FILE
bloodtag validate FILE
bloodtag set FILE [--dry-run] [--force] [--no-backup]
bloodtag batch MANIFEST
bloodtag discogs FILE [--token T] [--interval-ms N] [--dry-run] [--force] [--no-backup]
```

- `get` — parse the file and return canonical fields, raw metadata summary, unsupported frames/fields, warnings, format/version, and ID3v1 presence.
- `validate` — same parse/validation as `get` without modifying anything; intended as an agent preflight check.
- `set` — read a JSON patch object from stdin, apply it, write safely, re-parse and verify, and return the resulting metadata.
- `batch` — read a manifest JSON file describing multiple `set` operations; all operations are validated before any write.
- `discogs` — look the file up on the Discogs API, pick the earliest-year matching release, and fill *empty* canonical fields from it (see below).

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
- `date`/`year` are kept consistent: setting one derives the other when unambiguous.

### Batch manifest

```json
{
  "operations": [
    { "file": "a.mp3", "patch": { "title": "A" } },
    { "file": "b.flac", "patch": { "artist": "B" }, "discogs": true }
  ],
  "dry_run": false,
  "force": false,
  "no_backup": false,
  "discogs": { "token": "...", "interval_ms": 1100 }
}
```

- `discogs: true` on an operation runs a Discogs lookup for that file during the validation phase; fields the lookup fills that are empty in the file's tags are applied *before* the explicit `patch`, so the patch always wins on conflicts.
- `discogs.token` is optional when `DISCOGS_TOKEN` is set in the environment. `discogs.interval_ms` overrides the default 1100 ms minimum spacing between API calls.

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
  "filled": ["album", "artist", "track_number"]
}
```

`filled` lists the canonical fields the lookup actually set (i.e. ones that were empty).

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

`bloodtag discogs FILE` searches the [Discogs API](https://www.discogs.com/developers) for the file's release and fills metadata fields that are currently empty. It never overwrites existing values.

- **Token:** Discogs requires a personal access token. Provide it via `--token`, the `DISCOGS_TOKEN` environment variable, or `discogs.token` in a batch manifest.
- **Search:** uses `album_artist`/`artist` plus `album` when present; otherwise `artist` plus `track` (title). Among `type=release` results it picks the earliest `year` (original pressing), falling back to the first hit.
- **Release data:** `artist`/`album_artist` from release artists, `album` from the release title, `date`/`year` from `released` (falling back to the integer `year`), `genre` from `styles` (or `genres`), `comment` from the first label catno, and `track_number`/`track_total`/`disc_number`/`disc_total` from the matched tracklist position (matched by normalized title over the flat `tracklist`; disc assignment uses `disc-track` positions, vinyl side letters, numeric restarts, and `Disc N`/`CD N` headings, with disc totals derived from audio `formats`).
- **Rate limit:** API calls are spaced at least `interval_ms` apart (default 1100 ms, under Discogs' 60 req/min). Each file costs up to two calls (search + release).
- **Safety:** writes go through the same backup/verify pipeline as `set`; `--dry-run` shows the planned patch and match without writing.

## Safety semantics

- Default `set`/`batch` mode creates a sibling backup `<file>.bloodtag-backup` (then `-1`, `-2`, … if it exists) via file copy, then replaces the target through a sibling temp file + atomic rename (`std.sys.Fs.write_atomic`).
- `--dry-run` validates and returns the planned result without writing.
- `--force` or `--no-backup` skips backup creation. `--force` still validates syntax and fields.
- After every write the file is re-parsed and the requested canonical fields plus preserved metadata are verified; mismatch exits 4.
- MP3 audio bytes, ID3v1 trailer, and unrecognized ID3 frames are preserved byte-for-byte. ID3v1 is synchronized only when already present; it is never created.
- FLAC `STREAMINFO`, padding, seektable, application, cuesheet, and reserved blocks are preserved; Vorbis comment and picture blocks are rewritten.
- Rejected rather than silently rewritten: ID3v2 extended headers, unsynchronisation, frame compression/encryption/grouping, ID3v1-only files are still editable (a new ID3v2.4 tag is prepended), non-FLAC/non-MP3 inputs.

## Limitations

- Output tags are normalized to ID3v2.4 for MP3 (v2.3 input is read and rewritten as v2.4 UTF-8).
- Batch is all-or-nothing at the *validation* stage: every operation is parsed, patched, serialized, and verified in memory before any write. If an OS-level write fails mid-batch, earlier files may already be replaced; the error response identifies the failing file and per-file backups remain available for recovery.
- Picture image bytes are accepted but never emitted in responses (metadata only).
- `validate` checks parseability and canonical consistency; it does not prove writability.

## Layout

- `main.blood` — CLI dispatch, JSON envelopes, safe-write pipeline, batch orchestration
- `discogs.blood` — Discogs API client, rate gate, release matching, empty-field patch building
- `model.blood` — canonical fields, patch/manifest/response types, error codes
- `bin.blood` — endian/synchsafe/UTF-8/Latin-1 primitives
- `mp3.blood` — ID3v2 parse/write, ID3v1 sync
- `flac.blood` — FLAC block chain, Vorbis comments, picture blocks
- `tags.blood` — canonical mapping and patch application
- `bloodtag_tests.blood` — unit tests (`blood test --engine vm`)
- `schemas/` — JSON Schema documents for agent contracts
