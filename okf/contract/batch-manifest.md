---
type: JSON Contract
title: bloodtag batch manifest
description: The JSON manifest file read by `bloodtag batch`. Contains an operations array plus manifest-level dry_run/force/no_backup flags and an optional discogs block.
resource: ../../schemas/batch-manifest.schema.json
tags: [contract, json, batch, manifest, schema]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../../README.md
    title: bloodtag README
    author: "human:steve"
  - id: schema
    resource: ../../schemas/batch-manifest.schema.json
    title: batch manifest JSON Schema
    author: "human:steve"
---

# Shape

```json
{
  "operations": [
    { "file": "a.mp3", "patch": { "title": "A" } },
    { "file": "b.flac", "patch": {}, "discogs": true,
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
  "recognizer": { "cmd": "python", "args": ["tools/shazam_recognizer.py"] }
}
```

# Fields

- `operations` — required, non-empty array. Each item requires `file` and
  `patch` (a [patch object](patch-object.md)); `discogs: true` runs a Discogs
  lookup for that file during the validation phase.
- `discogs_release_id` — optional per-item Discogs release pin; skips the
  search and fetches `/releases/{id}` directly.
- `acoustid` — optional per-item boolean; runs the AcoustID/fpcalc preflight
  before matching (only meaningful with `discogs: true`).
- `sibling_hints` -- optional top-level default or per-item override (off by
  default). When true for a Discogs item with no artist, bloodtag may infer a
  Discogs search seed from tagged siblings with the same normalized filename
  base title, subject to consensus and cover-song guards. The target directory
  is checked first. Top-level `sibling_dirs` optionally adds recursively scanned
  external reference roots; batch builds that filename-only index once per run.
  Top-level `sibling_index` names `bloodtag scan --jsonl` exports, enables
  sibling hints by default, and loads their tag metadata once per batch run as a
  lower tier after recursive sibling directories without opening indexed audio.
- `filename_hints` -- optional top-level default or per-item override (off by
  default). It is the lowest-priority `Artist - Title` filename seed, used only
  for artist/title evidence still empty after tags/patch, AcoustID, recognizer,
  and sibling hints, and still subject to Discogs verification and unsafe guards.
- `dry_run`, `force`, `no_backup` — manifest-level write flags, same meaning
  as the `set` flags.
- `discogs.token` — optional when `DISCOGS_TOKEN` is set in the environment.
- `discogs.interval_ms` — overrides the default 1100 ms minimum spacing
  between Discogs API calls.
- `discogs.genre` / `discogs.style` / `discogs.year` � optional crate-level
  search filters appended as `genre=`, `style=`, and `year=` query parameters
  to every Discogs search fallback pass. Per-item `discogs_genre`,
  `discogs_style`, and `discogs_year` override them (an empty override string
  disables a top-level filter for that item). Omit them for unfiltered searches.
- `acoustid.api_key` — optional when `ACOUSTID_API_KEY` is set in the
  environment.
- `acoustid.fpcalc` — path to the `fpcalc` binary (default: `fpcalc` on
  PATH).
- `acoustid.min_score` — minimum AcoustID recording score for a confident
  match (default 0.80).
- `recognizer` — optional per-item boolean. When top-level `recognizer.cmd`
  is configured, the fallback is enabled by default whenever AcoustID is
  absent, misses, or conflicts; `false` opts the item out and `true` requests
  it explicitly.
- `recognizer.cmd` / `recognizer.args` — top-level secondary recognizer hook,
  run as `<cmd> [args...] <FILE>` with a 60 second timeout. It must print the
  recognizer JSON contract documented by [bloodtag discogs](../commands/discogs.md),
  which accepts optional `artist`, `title`, `album`, `genre`, `year`, `date`,
  and `confidence` fields.

# Ordering guarantee

An item's Discogs-filled fields are applied *before* its explicit `patch`, so
the patch always wins on conflicts. See [bloodtag discogs](../commands/discogs.md)
and [batch](../commands/batch.md).
