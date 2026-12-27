---
type: CLI Command
title: bloodtag discogs
description: Search the Discogs API for the file's release, pick the earliest-year matching release, and fill empty canonical fields from it. Never overwrites existing values.
tags: [command, write, discogs, backfill]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag discogs FILE [--token T] [--interval-ms N] [--dry-run] [--force] [--no-backup]
```

Supports the same write flags as [set](set.md). The Discogs token comes from
`--token`, the `DISCOGS_TOKEN` environment variable, or `discogs.token` in a
batch manifest. If no token is available, ask the user for one (Discogs →
Settings → Developers → personal access token) rather than guessing.

# Behavior

Searches the [Discogs API](https://www.discogs.com/developers) using
`album_artist`/`artist` + `album` when present, else `artist` + `track`
(title). Among `type=release` results it picks the **earliest `year`**
(original pressing), falling back to the first hit. It then fills only fields
that are currently empty: `artist`, `album_artist`, `album`, `date`/`year`,
`genre` (from `styles`, fallback `genres`), `comment` (first label catno), and
`track_number`/`track_total`/`disc_number`/`disc_total` from the matched
tracklist position.

Writes go through the same backup/verify pipeline as `set`. The response adds
a `discogs` object with `release_id`, `title`, `artists`, `released`, `uri`,
matched `track`/`track_position`, and `filled` — the canonical fields the
lookup actually set. `filled: []` means a match was found but nothing was
empty.

# Rate limit

API calls are spaced at least `interval_ms` apart (default 1100 ms, under
Discogs' 60 req/min). Each file costs up to two calls (search + release). Do
not parallelize or shorten the interval for bulk runs — batch items with
`"discogs": true` are the supported bulk path. See
[Discogs backfill](../playbooks/discogs-backfill.md).
