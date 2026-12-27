---
type: Playbook
title: Discogs backfill
description: How bloodtag's Discogs lookup works — search strategy, earliest-year release selection, empty-field-only fills, rate limits, and token handling — plus the recommended dry-run flow.
tags: [playbook, discogs, backfill, rate-limit]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: skill
    resource: ../../.devin/skills/bloodtag/SKILL.md
    title: bloodtag agent skill
    author: "human:steve"
  - id: discogs-src
    resource: ../../discogs.blood
    title: discogs.blood source
    author: "human:steve"
---

# Token

Discogs requires a personal access token. Resolution order: `--token`,
manifest `discogs.token`, then the `DISCOGS_TOKEN` environment variable. If the
user has not supplied one, ask for it (Discogs → Settings → Developers →
generate a personal access token) rather than guessing.

# Matching

- Search uses `album_artist`/`artist` plus `album` when present; otherwise
  `artist` plus `track` (title).
- Among `type=release` results it picks the **earliest `year`** (original
  pressing), falling back to the first hit.
- Release data maps to canonical fields: artists → `artist`/`album_artist`,
  release title → `album`, `released` (fallback integer `year`) → `date`/`year`,
  `styles` (fallback `genres`) → `genre`, first label catno → `comment`, and
  tracklist position → `track_number`/`track_total`/`disc_number`/`disc_total`.
- Tracklist matching is by normalized title over the flat `tracklist`;
  disc assignment uses `disc-track` positions, vinyl side letters, numeric
  restarts, and `Disc N`/`CD N` headings. Disc totals derive from audio
  `formats`.

# Constraints

- **Empty fields only.** The lookup never overwrites existing values; in batch
  items the explicit `patch` is applied after the lookup fill, so the patch
  wins on conflicts.
- **Rate limit.** Calls are spaced ≥ `interval_ms` (default 1100 ms; Discogs
  allows 60 req/min). Each file costs up to two calls (search + release). Do
  not parallelize or shorten this for bulk runs.
- **Verify the match.** `filled: []` means the lookup matched but nothing was
  empty — check `release_id`/`uri` in the `discogs` response object before
  trusting a bulk run.

# Recommended flow

1. `bloodtag discogs FILE --dry-run` — inspect the `discogs` match block.
2. If the release is right, re-run without `--dry-run`.
3. For many files, build a batch manifest with `"discogs": true` per item and
  `discogs.token`/`interval_ms` at the top level; dry-run a sample first.
