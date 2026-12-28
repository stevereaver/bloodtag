# `bloodtag` Agent Prompts — Music Collection Organization

Ten reusable, path-agnostic prompts for directing AI agents to audit, clean, identify, and organize MP3/FLAC music collections using `bloodtag`, ranging from simple read-only checks to full multi-pass library pipelines.

> **Before running:**
> - Replace `<MUSIC_DIR>` and `<OUTPUT_DIR>` with your folders (and ensure `bloodtag` is on `PATH` or pass its path).
> - Set `DISCOGS_TOKEN` (and `ACOUSTID_API_KEY` if using `--acoustid` with `fpcalc`) in your environment.
> - Every prompt that modifies tags starts with `--dry-run` so you can review changes before writing.

---

## 1. Quick Folder Tag Audit *(Beginner — Read-Only)*

```text
Use `bloodtag validate` and `bloodtag get` on every audio file in `<MUSIC_DIR>` (read-only — do not modify any files).

Summarize:
- Total files by format and tag version (ID3v2.2, ID3v2.3, ID3v2.4, tagless MP3, FLAC)
- Any corrupt or unsupported files with their error codes
- How many files are missing Artist, Title, Genre, or Release Year
```

---

## 2. Export a Full Library Metadata CSV *(Beginner — Read-Only)*

```text
Recursively scan `<MUSIC_DIR>` and all subdirectories using `bloodtag get` (read-only).

Export an Excel-friendly UTF-8 CSV to `<OUTPUT_DIR>/library_metadata.csv` with columns:
rel_path, subfolder, filename, format, version, artist, title, album, genre, year, track_number, track_total, comment, warnings, error_code, error_message.

When finished, give me a per-subfolder summary showing how many tracks are missing Genre or Release Year.
```

---

## 3. Clean Up Spam & Placeholder Tags *(Easy — Safe Dry-Run)*

```text
Inspect all MP3 and FLAC files in `<MUSIC_DIR>` with `bloodtag get` and find files with junk or placeholder metadata:
- Genre set to `Other`, `Unknown`, `None`, or a website URL/domain
- Year set to `0` or `0000`
- Album or Comment containing download-site spam or release-group URLs

Build a `bloodtag batch` manifest with `"dry_run": true` that removes only those placeholder/spam fields via `clear`. Show me a table of proposed removals and wait for my approval before running with `"dry_run": false` (keep automatic backups enabled).
```

---

## 4. Backfill Missing Genre & Release Year via Discogs *(Intermediate)*

```text
Using `bloodtag` and `DISCOGS_TOKEN`, find all MP3/FLAC files in `<MUSIC_DIR>` that already have Artist and Title but are missing Genre or Release Year (or have placeholder Genre values like `Other`).

Run a `bloodtag batch` dry-run (`"discogs": true`, `"dry_run": true`) respecting the default 1100ms API rate limit.

Show me a table with: File | Matched Release | Genre (Before -> After) | Year (Before -> After) | Confidence | Warnings.
Do not write anything yet — list any `low`-confidence or `unsafe` matches separately for manual review.
```

---

## 5. Narrow Ambiguous Genre Crates with Discogs Filters & Pinning *(Intermediate)*

```text
`<MUSIC_DIR>` contains tracks from a specific era/genre (e.g. `<GENRE>` / `<STYLE>` / `<YEAR_OR_DECADE>`) where many files have noisy DJ titles (BPM/key prefixes, vinyl side codes, junk bracket tags) or missing artists.

Run `bloodtag discogs --dry-run` with `--discogs-genre <GENRE>` (and `--discogs-style` / `--discogs-year` as appropriate).

For any track that lands at `low` confidence or has multiple plausible matches, show me the top 3 Discogs `candidates` (release ID, artist, title, year, matched track, duration diff, URI) so I can choose exact `--release-id` values to pin in the final batch manifest.
```

---

## 6. Identify Untagged & Mislabeled Tracks with AcoustID + Recognizer Fallback *(Intermediate-Advanced)*

```text
Run a `bloodtag batch` dry-run on `<MUSIC_DIR>` using all three identification layers:
- Discogs (`DISCOGS_TOKEN`)
- AcoustID (`ACOUSTID_API_KEY` + `fpcalc`, `"acoustid": true`)
- Secondary audio recognizer fallback (`<RECOGNIZER_CMD>`, `"recognizer": true`)

Highlight:
1. Untagged or generically named files (e.g. `Track 01`) identified purely from audio
2. Any files where AcoustID reports conflicting recordings and the secondary recognizer resolves the track
3. Any files where audio recognition strongly disagrees with the existing filename or tags

Output a review table with File | Current Tags | Identified Artist & Title | Genre | Release Year | Source | Confidence | Warnings. Wait for approval before writing.
```

---

## 7. Rescue Untagged Alternate Mixes & Vinyl Sides with Sibling Hints *(Advanced)*

```text
Scan `<MUSIC_DIR>` for files missing `artist` (such as untagged alternate mixes, dubs, or vinyl sides in the same folder as tagged mixes of the same track) and run a `bloodtag batch` dry-run with `"sibling_hints": true`, `"discogs": true`, `"acoustid": true`, and `"recognizer": true`.

Show me every file where `sibling_hint` inferred an artist from a sibling in the same directory, including:
- The sibling file used as the hint
- Whether Discogs verified the tracklist, Genre, and original Release Year
- Any sibling conflicts or cover-song mismatches that were safely skipped

Wait for my confirmation before writing.
```

---

## 8. Library Health Triage & Quarantine Report *(Advanced — Maintenance)*

```text
Run a full `bloodtag validate` sweep across `<MUSIC_DIR>` (recursive) and classify every failing or problematic file without modifying or moving anything:
1. 0-byte or all-zero corrupt audio files
2. Unsupported or misnamed containers (e.g. `.wav`/`.m4a`/`.wma`, or WAV/MP4 files renamed `.mp3`)
3. Unsupported ID3v2 features (extended headers, unsynchronisation, compressed/encrypted frames) or oversized files (>512 MB)
4. ID3v2.2 files that will drop unmappable 3-character frames if upgraded to ID3v2.4

Save a structured report to `<OUTPUT_DIR>/library_triage.csv` and propose a safe reviewable script to quarantine only confirmed corrupt files into `<OUTPUT_DIR>/_quarantine` after I approve the list.
```

---

## 9. Backfill Tags & Plan a Genre / Decade Folder Structure *(Advanced)*

```text
I want to organize `<MUSIC_DIR>` into folders structured as `<Primary Genre>/<Decade>/<Artist> - <Title>.<ext>`, prioritizing original release years over later compilation reissues.

Run this in two dry-run phases (do not edit tags or move files yet):
- **Phase 1:** Run `bloodtag batch` (`"dry_run": true`) with Discogs, AcoustID, recognizer fallback, and `"sibling_hints": true` on files missing Genre, Year, Artist, or Title.
- **Phase 2:** Combine existing and proposed tags into a CSV move plan at `<OUTPUT_DIR>/sort_plan.csv` with columns:
  `source_path, target_path, genre, year, confidence, status` (`ready`, `needs_review`, `collision`, `corrupt`).

Flag filename collisions, low-confidence matches, and multi-genre tracks needing a primary-genre rule before we execute anything.
```

---

## 10. Full End-to-End Library Overhaul Pipeline *(Expert — Multi-Pass)*

```text
Perform a safe, multi-pass metadata overhaul on `<MUSIC_DIR>` (including all subdirectories) using `bloodtag`, prioritizing accurate **Genre** and **original Release Year** while preserving existing artwork, unknown DJ/player frames, and audio bytes:

1. **Baseline Snapshot:** Scan all files with `bloodtag get` and save `<OUTPUT_DIR>/before.csv`.
2. **Filter Scope:** Select only files missing Genre, missing Year, carrying placeholder/spam Genre, or missing Artist/Title. Skip already-clean tracks and log corrupt/unsupported files separately.
3. **Chunked Dry-Run Backfill:** Run `bloodtag batch` (`"dry_run": true`) in chunks of 50 files with Discogs, AcoustID, secondary recognizer fallback, and `"sibling_hints": true`. Save planned updates to `<OUTPUT_DIR>/plan.csv`.
4. **Gate & Review:** Split results into:
   - **Auto-ready:** `high`/`medium` confidence with no `unsafe` warnings
   - **Manual review:** `low` confidence, unresolved conflicts, or unmatched tracks — include top 3 Discogs `candidates` and release IDs so I can pin exact releases via `discogs_release_id`
5. **Stop for Approval:** Present the summary counts and manual-review table. Only after I confirm, run the approved `bloodtag batch` manifests with automatic `.bloodtag-backup` files enabled, verify zero `verify_failed` (`exit 4`) errors, and export `<OUTPUT_DIR>/after.csv` with a before/after summary.
```
