---
type: JSON Contract
title: bloodtag response envelope
description: The single JSON object every bloodtag command prints on stdout. Success has ok:true plus command-specific fields; failure has ok:false and an error object with a code.
resource: ../../schemas/response.schema.json
tags: [contract, json, response, schema]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../../README.md
    title: bloodtag README
    author: "human:steve"
  - id: schema
    resource: ../../schemas/response.schema.json
    title: response JSON Schema
    author: "human:steve"
---

# Envelope

Every command prints exactly one JSON object on stdout. Check `ok` first;
diagnostics go to stderr, so do not scrape stderr for status.

Success shape:

```json
{
  "ok": true,
  "command": "set",
  "file": "song.mp3",
  "format": "mp3",
  "version": "2.4",
  "id3v1": false,
  "fields": { "title": "...", "artist": "..." },
  "pictures": [],
  "raw": [{ "id": "TIT2", "size": 12 }],
  "unsupported": ["GEOB"],
  "warnings": [],
  "backup": "song.mp3.bloodtag-backup",
  "dry_run": false
}
```

`batch` returns `{ "ok": true, "command": "batch", "results": [ ... ] }`
with one per-file response per operation.

`scan` returns a summary envelope. A completed scan exits 0 even when
individual files fail; inspect `failed` and the aggregated `errors` buckets:

```json
{
  "ok": true, "command": "scan", "root": "E:\\Music",
  "total_files": 1000, "scanned_ok": 980, "failed": 20,
  "written_rows": 1000,
  "formats": [{ "format": "mp3", "version": "2.4", "count": 980 }],
  "missing": { "artist": 10, "title": 8, "both_artist_title": 6,
               "genre": 100, "placeholder_genre": 30, "year": 200 },
  "errors": [{ "code": "unsupported", "message": "...", "count": 20 }],
  "csv": "library.csv", "jsonl": null
}
```

# Failure shape

```json
{ "ok": false, "command": "set", "file": "song.mp3",
  "error": { "code": "unsupported", "message": "..." } }
```

`error.code` values and their exit codes are listed in
[exit codes](exit-codes.md).

# Notable fields

- `fields` — canonical metadata; absent values are `null`.
- `pictures` — metadata only; image bytes are never emitted in responses.
- `format` is `"mp3"`, `"flac"`, or `"m4a"`. `version` is `"2.2"`, `"2.3"`,
  or `"2.4"` for tagged MP3 input and `null` for FLAC/M4A; `id3v1` is likewise
  `null` outside MP3. Writes normalize MP3 tags to ID3v2.4 UTF-8; on an
  ID3v2.2 upgrade, `unsupported` identifies unrecognized three-character
  frames and `warnings` reports any such frames dropped instead of being
  emitted corruptly. For M4A, `raw` summarizes ilst atoms and `unsupported`
  lists non-canonical atom IDs that were preserved.
- `discogs` — present on `discogs` commands and batch items with
  `"discogs": true`; includes `release_id`, `title`, `artists`, `released`,
  `uri`, matched `track`/`track_position`, `filled`, `confidence`,
  `confidence_level`, `source` (`"discogs"`, `"acoustid+discogs"`,
  `"acoustid"`, `"recognizer+discogs"`, `"recognizer"`, or `"pinned"`), and
  ranked `candidates`. See
  [bloodtag discogs](../commands/discogs.md).
- `backup` — path of the sibling backup created for the write, when any.
