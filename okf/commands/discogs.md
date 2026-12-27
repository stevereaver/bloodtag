---
type: CLI Command
title: bloodtag discogs
description: Search the Discogs API for the file's release, score candidate releases, and fill empty canonical fields from the best match. Never overwrites existing values.
tags: [command, write, discogs, backfill, acoustid]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag discogs FILE [--token T] [--interval-ms N] [--release-id ID]
                     [--acoustid] [--acoustid-key K] [--fpcalc PATH] [--min-score F]
                     [--dry-run] [--force] [--no-backup]
```

Supports the same write flags as [set](set.md). The Discogs token comes from
`--token`, the `DISCOGS_TOKEN` environment variable, or `discogs.token` in a
batch manifest. If no token is available, ask the user for one (Discogs →
Settings → Developers → personal access token) rather than guessing.

# Behavior

Searches the [Discogs API](https://www.discogs.com/developers) using
`album_artist`/`artist` + `album` when present, else `artist` + `track`
(title). `/database/search` hits are scored on artist alignment — an exact
normalized artist match beats a substring (`"Fire"` will not pick an
`"Earth, Wind & Fire"` release), and unrelated artists are dropped when a
known artist is queried. The top candidates (up to 5) are fetched and
re-scored on artist match, tracklist match (exact title + mix descriptor >
base title > no match), and audio-duration proximity (file duration is read
from the MP3/FLAC audio itself; Discogs `MM:SS` track durations are parsed).
Earliest year is only a tiebreak among verified matches — a release that
actually contains the track always beats an older `track: null` hit.

Track matching is punctuation-insensitive (`"Damn It"` matches `"Damn' It"`),
preserves mix/version descriptors (`(Fly Version)`, `(Club Mix)`), and
strips Discogs ` (N)` disambiguation suffixes from artist names.
`disc_number`/`disc_total` are only written for multi-disc releases.

It then fills only fields that are currently empty: `title` (from the
matched tracklist title, falling back to the AcoustID title when no tracklist
row matches), `artist`, `album_artist`, `album`, `date`/`year`, `genre` (from
`styles`, fallback `genres`), `comment` (first label catno), and
`track_number`/`track_total`/`disc_number`/`disc_total` from the matched
tracklist position.

# Release pinning

`--release-id ID` (or `"discogs_release_id"` on a batch item) skips
`/database/search` and fetches `/releases/{id}` directly — still matching
track/duration and filling only empty fields. Use it after inspecting
`candidates` in a `--dry-run` response.

# Confidence and the unsafe guard

The response's `discogs` object includes `confidence` (0–100),
`confidence_level` (`"high"`/`"medium"`/`"low"`), `source`
(`"discogs"`/`"acoustid+discogs"`/`"acoustid"`/`"pinned"`), and `candidates`
— the ranked releases considered. Unless `--dry-run` or `--force` is given,
a match with `track: null` (when a title was provided) or
`confidence_level: "low"` fails with `code: "unsafe"` (exit 3) rather than
writing a bad match. `--dry-run` always returns the full match, candidates,
and warnings for inspection.

# AcoustID preflight

`--acoustid` runs an optional audio-fingerprint preflight before the Discogs
match: `fpcalc -json FILE` (Chromaprint; install it or pass `--fpcalc PATH`),
then `api.acoustid.org/v2/lookup` (≤3 req/s), picking the best recording
above `--min-score` (default 0.80). A confident hit can pin the Discogs
release through the MusicBrainz release's `url-rels`, or seed the search
with verified artist/title/album/duration (`source: "acoustid+discogs"`).
With no Discogs match at all, empty fields may be filled from AcoustID
metadata (`source: "acoustid"`). No confident AcoustID hit falls back to
the plain text search with a warning. The API key comes from
`--acoustid-key`, `ACOUSTID_API_KEY`, or `"acoustid": { "api_key": ... }` in
a batch manifest.

# Rate limit

API calls are spaced at least `interval_ms` apart (default 1100 ms, under
Discogs' 60 req/min). Each file costs one search plus up to five release
fetches. Do not parallelize or shorten the interval for bulk runs — batch
items with `"discogs": true` are the supported bulk path. See
[Discogs backfill](../playbooks/discogs-backfill.md).
