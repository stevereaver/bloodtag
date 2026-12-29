---
type: JSON Contract
title: bloodtag patch object
description: The JSON patch object read from stdin by `set` and used as `patch` in batch manifest items. Omitted fields are unchanged; `clear` deletes fields.
resource: ../../schemas/patch.schema.json
tags: [contract, json, patch, schema]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../../README.md
    title: bloodtag README
    author: "human:steve"
  - id: schema
    resource: ../../schemas/patch.schema.json
    title: patch JSON Schema
    author: "human:steve"
---

# Fields

Canonical fields, all optional:

| Field | Type | Notes |
| :---- | :---- | :---- |
| `title`, `artist`, `album`, `album_artist`, `composer`, `comment`, `genre`, `lyrics` | string or null | Text metadata. |
| `track_number`, `track_total`, `disc_number`, `disc_total` | integer ≥ 0 or null | Track/disc positions and totals. |
| `date`, `year` | string or null | Kept consistent: setting one derives the other when unambiguous; zero placeholders (`"0"`, `"0000"`) are unset and only valid four-digit non-zero years are retained. |
| `pictures` | array or null | Replaces the full picture list; see below. |
| `clear` | array of field names or null | Removes the listed fields (`title` … `lyrics`, `pictures`). |

# Semantics

- **Omitted means unchanged.** JSON `null` is treated the same as an omitted
  field — use `clear` to delete a value.
- **Unknown fields are rejected** with `invalid_json` (exit 2).
- **`pictures` replaces the whole list.** Each entry needs an `image/*`
  `mime_type`, exactly one of `data_base64` or `path`, and optional `type`
  (0–255, default 3) and `description`. M4A `covr` accepts only JPEG/PNG; picture descriptions and
  non-front-cover types cannot be represented and are normalized away.
- `date`/`year` consistency is automatic; do not try to keep them in sync
  manually. Invalid or zero placeholder years are dropped during normalization
  rather than written in a form that cannot roundtrip.
