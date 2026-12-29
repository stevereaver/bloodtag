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
  `artist` plus `track` (title). Discovery cascades through a rate-gated
  fallback ladder: structured base-title search (trailing mix/version suffix
  removed only for the query), then — when that pass is weak, including when an
  unofficial scene/Beatport pack `album` misses — albumless `artist + track`
  and 12-inch `release_title=<base title>` searches, then free-text `q=`
  searches with and without the mix. It stops when a pass has a real tracklist
  match with non-low confidence.
- `/database/search` hits are scored on artist alignment (exact normalized
  match beats substring/token containment; unrelated artists are dropped when a
  known artist is queried in a structured pass), then the top candidates (up to
  5 per pass) are fetched and re-scored on artist match, tracklist match, and
  audio-duration proximity. Earliest year is a tiebreak among verified matches;
  tied score and year use the smaller `duration_diff_s`.
- Track matching ignores punctuation (`"Damn It"` matches `"Damn' It"`),
  preserves mix/version descriptors (`(Fly Version)`, `(Club Mix)`), strips
  ` (N)` disambiguation suffixes from artist names, and uses the file's audio
  duration (MP3 frame/Xing or CBR fallback, FLAC STREAMINFO, M4A `mvhd`) against Discogs
  track durations as a scoring signal.
- Before search/matching, DJ and ripper title noise is normalized internally:
  BPM + Camelot prefixes (`150 - 3A -`, `130 5A`), numeric/vinyl positions
  (`031_`, `208 -`, `08-`, `A1 -`, `B02-`), trailing audio extensions,
  duplicate `(1)` markers, unknown-mix markers, parenthesized or bare trailing
  domain/URL spam (for example `(0daymusic.org)`, ` www.0dayrelease.com`, or
  `.0dayrelease.com`), and bracketed ripper stamps are removed. Musical descriptors such as `(Extended Mix)`,
  `(Vocal Version)`, `(Club Mix)`, and `(Fly Version)` remain available for
  mix-aware scoring. This does not overwrite a non-placeholder title tag.
- `--discogs-genre`, `--discogs-style`, and `--discogs-year` (or batch
  `discogs.genre`/`style`/`year`, or per-item `discogs_genre`/`discogs_style`/`discogs_year`
  overrides) append those non-empty filters to every
  `/database/search` fallback request, narrowing genre-specific crates and
  ambiguous titles. Empty/omitted filters preserve the old unfiltered search.
- `--sibling-hints` / batch `sibling_hints` is an opt-in seed for artistless
  files. It is filename-first for large folders: only `.mp3` / `.flac` / `.m4a` names
  sharing the normalized base title are opened for tags. Generic or very short
  titles are skipped, all tagged matching siblings must agree on a normalized
  artist, and an explicit artist prefix in the target filename rejects
  disagreeing siblings as a cover-song guard. The same directory is tier 1;
  repeatable `--sibling-dir` or top-level batch `sibling_dirs` adds recursive
  external reference roots as tier 2, indexed once per batch run. Repeatable
  `--sibling-index` or top-level batch `sibling_index` adds tier-3 tag metadata
  from `bloodtag scan --jsonl` exports without opening indexed audio files. The
  result seeds normal Discogs verification rather than being copied blindly,
  and is reported in a non-fatal `sibling_hint:` warning (with the external
  sibling path or scan-index source path).
- `--filename-hints` / batch `filename_hints` is a separate last-resort opt-in.
  It parses `Artist - Title` filenames after DJ/scene cleanup, skips generic or
  domain-shaped names, fills only artist/title evidence still missing after
  tags, AcoustID, recognizer, and sibling hints, and still requires normal
  Discogs verification plus the unsafe guard. Use is reported as `filename_hint:`.
- Artist-less searches with strong DJ metadata (BPM+Camelot prefix or a
  club/extended/dub/remix/edit descriptor) try `genre=Electronic` first when no
  explicit genre filter is configured, then fall back to unfiltered search only
  if that pass has zero candidates. Unpinned artist-less `source: "discogs"`
  matches are always capped low so they are unsafe for review rather than
  silently writing a guessed artist.
- `"discogs_release_id"` / `--release-id` pins a release and skips the
  search; use it after inspecting `candidates` in a dry run.
- Unless `--dry-run`/`--force`, a `track: null` match (with a known title) or
  `confidence_level: "low"` fails with `code: "unsafe"` (exit 3). A direct
  `source: "recognizer"` result with confidence >=0.80 and artist+title is
  exempt from the `track: null` guard because there is no Discogs release. A
  confident non-conflicting `source: "acoustid"` artist/title hit has the same
  exemption and carries `discogs: no matching release; using acoustid metadata`.
  A generic
  `Track NN`/`audiotrack NN` title with no artist and no real AcoustID title is
  capped to low confidence, so coincidental tracks literally named `Track NN`
  cannot auto-write. When AcoustID supplies a real title, that title is used
  for the tracklist match and title backfill instead of the placeholder.
- `--acoustid` / `"acoustid": true` runs an fpcalc + AcoustID preflight that
  ranks all recordings above threshold by linkage `sources`, recording-duration
  proximity, and existing/patch artist/title agreement. It can pin or seed the
  Discogs match (`source: "acoustid+discogs"`) or fill empty fields directly
  (`source: "acoustid"`). Non-compilation releasegroups are preferred. If only
  a compilation is linked, its pin/album do not seed Discogs, allowing the
  original single/album year to win; compilation metadata remains a
  no-Discogs-hit fallback. `fpcalc` stdout is parsed before its exit status, so
  valid fingerprint JSON is retained with a warning when Chromaprint exits
  non-zero after a corrupt tail frame; no usable fingerprint is a non-fatal
  AcoustID miss, while a missing/unspawnable binary still fails fast. If linked
  recordings disagree on both normalized
  artist and normalized title, the cluster is treated as poisoned: the warning
  names the conflicting `Artist - Title` pairs, the MusicBrainz pin is skipped,
  confidence is capped low, and non-dry-run writes are unsafe unless forced.
  Requires `fpcalc` on PATH or `--fpcalc`/`"fpcalc"`, and an API key via
  `--acoustid-key`, `ACOUSTID_API_KEY`, or `"acoustid": { "api_key": ... }`.
- `--recognizer-cmd` / top-level batch `"recognizer"` plugs in a secondary
  recognizer (Shazam/`shazamio`, ACRCloud, AudD, or any CLI matching the JSON
  stdout contract). In addition to `artist`/`title`/`album`/`confidence`, it
  may return `genre`, `year`, and `date` strings; `YYYY-MM-DD` dates supply
  the four-digit year, valid year-only values also become `date`, and zero
  placeholders are ignored. The hook runs when AcoustID is absent, misses, or
  conflicts; a successful artist/title takes precedence over the bad/missing
  AcoustID seed and reports `source: "recognizer+discogs"` or `"recognizer"`.
  Recognizer genre/date/year are fallback metadata: Discogs release values
  win when present, while the recognizer fills them when Discogs omits them
  or has no release.
- Release data maps to canonical fields: matched tracklist title → `title`
  (falling back to the AcoustID title when no tracklist row matches), artists →
  `artist`/`album_artist`, release title → `album`, `released` (fallback integer
  `year`) → `date`/`year`, `styles` (fallback `genres`) → `genre`, first label
  catno → `comment`, and tracklist position →
  `track_number`/`track_total`/`disc_number`/`disc_total` (disc fields only on
  multi-disc releases).
- Tracklist matching is by normalized title over the flat `tracklist`;
  disc assignment uses `disc-track` positions, vinyl side letters, numeric
  restarts, and `Disc N`/`CD N` headings. Disc totals derive from audio
  `formats`.

# Constraints

- **Empty fields only.** The lookup never overwrites existing values; in batch
  items the explicit `patch` is applied after the lookup fill, so the patch
  wins on conflicts. Placeholders count as empty for backfill: artist
  `"Unknown"`/`"Unknown Artist"`/`"Unknown Artists"` (case-insensitive), genre
  `"Other"`/`"Unknown"`/`"None"` (case-insensitive), genre/album values with
  URL/domain spam (`www.`, `http://`, `https://`, or common TLDs such as
  `.com`/`.net`/`.org`), zero date/year `"0"`/`"0000"`, generic CD-rip titles
  such as `Track 08`, and any title still ending in `.mp3`, `.flac`, or `.m4a`.
- **Rate limit.** Calls are spaced ≥ `interval_ms` (default 1100 ms; Discogs
  allows 60 req/min). A successful file usually costs one search plus up to
  five release fetches; fallback passes can add rate-gated searches/fetches.
  Do not parallelize or shorten this for bulk runs.
- **Verify the match.** Check `confidence_level`, `track`, and `candidates`
  in the `discogs` response object before trusting a bulk run; pin a better
  release with `discogs_release_id` when the top candidate is wrong.

# Recommended flow

1. `bloodtag discogs FILE --dry-run` — inspect the `discogs` match block,
   `confidence_level`, and `candidates`.
2. If the release is right, re-run without `--dry-run`; if a lower-ranked
   candidate is better, re-run with `--release-id <id>`.
3. For files with missing/ambiguous text tags, try `--acoustid` first (needs
   `fpcalc` and an AcoustID key), optionally with `--recognizer-cmd` as a
   fallback for AcoustID misses or poisoned conflicting clusters. For untagged
   alternate mixes/vinyl sides beside tagged siblings, consider `--sibling-hints`
   (plus `--sibling-dir` for a reference library) and inspect the emitted
   `sibling_hint:` warning before writing. Use `--filename-hints` only as a
   last resort for completely tagless files.
4. For many files, build a batch manifest with `"discogs": true` per item and
   `discogs.token`/`interval_ms` (plus optional crate `genre`/`style`/`year`
   filters) at the top level; dry-run a sample first.
