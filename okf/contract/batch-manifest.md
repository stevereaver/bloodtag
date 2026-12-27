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
    { "file": "b.flac", "patch": {}, "discogs": true }
  ],
  "dry_run": false,
  "force": false,
  "no_backup": false,
  "discogs": { "token": "...", "interval_ms": 1100 }
}
```

# Fields

- `operations` — required, non-empty array. Each item requires `file` and
  `patch` (a [patch object](patch-object.md)); `discogs: true` runs a Discogs
  lookup for that file during the validation phase.
- `dry_run`, `force`, `no_backup` — manifest-level write flags, same meaning
  as the `set` flags.
- `discogs.token` — optional when `DISCOGS_TOKEN` is set in the environment.
- `discogs.interval_ms` — overrides the default 1100 ms minimum spacing
  between Discogs API calls.

# Ordering guarantee

An item's Discogs-filled fields are applied *before* its explicit `patch`, so
the patch always wins on conflicts. See [bloodtag discogs](../commands/discogs.md)
and [batch](../commands/batch.md).
