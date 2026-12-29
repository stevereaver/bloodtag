# Directory Update Log

## 2026-12-27

* **Creation**: Established the bundle — tool overview, five command concepts, four JSON contract concepts, two playbooks, and two internals references, per OKF v0.3.
* **2026-12-27 compatibility update**: Documented ID3v2.2 read/upgrade semantics (including dropped unmappable three-character frames) and the Discogs vinyl fallback ladder, duration tie-break, and compilation-aware AcoustID seeding.
* **2026-12-27 real-world compatibility update**: Documented zero-placeholder year normalization, leading-zero MP3 frame-sync scanning, ID3 numeric genre decoding, placeholder backfill values, and safe handling of generic `Track NN` rip titles.
* **2026-12-27 AcoustID conflict hardening**: Documented multi-recording AcoustID ranking, poisoned-cluster conflict warnings/low-confidence guards, and the pluggable secondary recognizer fallback contract.
* **2026-12-28 recognizer metadata contract**: Documented optional recognizer `genre`/`year`/`date`, date-year normalization, no-release backfill warnings, Discogs fallback precedence, and high-confidence recognizer match boosting.
* **2026-12-28 DJ crate search update**: Documented DJ/ripper title cleanup for Discogs search and optional CLI/batch `genre`/`style`/`year` search filters.
* **2026-12-28 real-world MP3 edge cases**: Documented resilient partial-decode `fpcalc` handling, bare URL/domain spam cleanup and placeholder backfill, scene-pack albumless Discogs retries, and non-fatal confident AcoustID no-release fallback.
* **2026-12-28 hint fallback update**: Documented opt-in lowest-priority filename hints and two-tier recursive cross-directory sibling search with batch index caching.
* **2026-12-29 scan inventory**: Added the `scan` command concept, CSV/JSONL inventory contract, aggregate summary response fields, scan exit-code semantics, and positioned large-file read behavior.
* **2026-12-29 format compatibility update**: Documented ID3v2 unsynchronisation decoding (tag-level v2.2/v2.3, per-frame/data-length-indicator v2.4) and the 64 MiB metadata-only ceiling for read-only inspection of files larger than 512 MiB.
* **2026-12-29 M4A/MP4 support**: Documented ISO BMFF/iTunes `ilst` metadata, positioned `moov` reads, `mvhd` duration, DRM rejection, unknown-atom preservation, and faststart `stco`/`co64` chunk-offset rewrite safety.
