---
type: Reference
title: Audio formats and safety semantics
description: How bloodtag reads and writes MP3 (ID3v2.2/v2.3/v2.4, ID3v1), FLAC (Vorbis comments, picture blocks), and M4A/MP4 audio (ISO BMFF iTunes ilst atoms), what it preserves byte-for-byte, what it rejects, and known limitations.
tags: [internals, formats, id3, flac, m4a, mp4, safety, limitations]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../../README.md
    title: bloodtag README
    author: "human:steve"
  - id: skill
    resource: ../../.devin/skills/bloodtag/SKILL.md
    title: bloodtag agent skill
    author: "human:steve"
---

# MP3 (ID3)

- Reads ID3v2.2, ID3v2.3, and ID3v2.4; output tags are normalized to
  **ID3v2.4 UTF-8**. Canonical v2.2 frames are mapped to their modern
  equivalents (`TT2` to `TIT2`, `TYE` to year/date, `COM` to `COMM`,
  `PIC` to `APIC`, and so on); `PIC` image formats such as `JPG`/`PNG`
  become `image/jpeg`/`image/png`.
- Audio bytes, the ID3v1 trailer, and unrecognized ID3v2.3/v2.4 frames are
  preserved byte-for-byte. ID3v1 is synchronized only when already present; it
  is never created. ID3v1-only files are still editable -- a new ID3v2.4 tag is
  prepended.
- Unrecognized three-character ID3v2.2 frames cannot be represented in a v2.4
  tag. They are reported in `unsupported` on read, dropped on upgrade rather
  than emitted as corrupt three-byte frame IDs, and called out in `warnings`.
- MP3 detection and duration parsing scan past up to 64 KiB of leading zero
  padding before an `ID3` header or a valid MPEG frame sync (including valid
  layer/bitrate bits). Files that are entirely zero padding, or non-MP3 text,
  remain `unsupported`.
- ID3v2 unsynchronisation is decoded on input: tag-level unsynchronisation
  for v2.2/v2.3 and per-frame unsynchronisation/data-length indicators for
  v2.4. Rewrites emit clean, non-unsynchronised ID3v2.4.
- Numeric ID3 genre references in `TCON` are decoded with the standard
  ID3v1/Winamp table (0..191): bare `(31)` becomes `Trance`, while an explicit
  trailing refinement such as `(17)Alt Rock` wins and becomes `Alt Rock`.
- Placeholder zero years/dates (`TYER`/`TDRC` values `"0"` or `"0000"`) are
  treated as unset. `year` is populated only for a valid four-digit non-zero
  year so it can roundtrip through the normalized `TDRC` output.

# FLAC

- `STREAMINFO`, padding, seektable, application, cuesheet, and reserved blocks
  are preserved; Vorbis comment and picture blocks are rewritten. FLAC `YEAR`
  and `DATE` values of `"0"`/`"0000"` are treated as unset with the same
  four-digit non-zero year roundtrip rule as MP3.

# M4A/MP4 (ISO BMFF iTunes ilst)

- Detection uses the `ftyp` box and audio/MP4 brands (`M4A `, `M4B `, `mp42`,
  `mp41`, `isom`, `iso2`, `qt  `), with a `.m4a` filename fallback for less
  common ISO BMFF brands. Responses report `format: "m4a"`, `version: null`,
  and `id3v1: null`.
- Metadata is read from `moov`/`udta`/`meta`/`ilst`; `meta` is treated as a
  FullBox. Canonical mappings are `\xA9nam` title, `\xA9ART` artist, `\xA9alb`
  album, `aART` album artist, `\xA9wrt` composer, `\xA9cmt` comment, `\xA9gen`
  genre, numeric legacy `gnre` genre fallback, `trkn`/`disk` number+total
  pairs, `\xA9day` date/year, `\xA9lyr` lyrics, and JPEG/PNG `covr` pictures.
  Unrecognized ilst atoms are preserved byte-for-byte, summarized in `raw`,
  and listed in `unsupported`.
- Rewrites use UTF-8 text data atoms and write genre as `\xA9gen` rather than
  duplicating legacy `gnre`. Missing `udta`, `meta`, `hdlr`, or `ilst` boxes
  are created when needed. Other moov boxes and non-canonical ilst atoms are
  preserved.
- Duration comes from `moov`/`mvhd` version 0 or 1 timescale/duration for
  Discogs duration scoring.
- DRM-protected files are rejected with `unsupported` (exit 3): major or
  compatible brand `M4P `, or `sinf`/`drms`/`drmi` in the sample-description
  chain.

# Chunk offsets and mdat preservation

`mdat` audio bytes are never rewritten. When `moov` follows `mdat`, the audio
offset is unchanged and chunk tables are untouched. In faststart files (`moov`
before `mdat`), bloodtag first tries to resize an immediately adjacent `free`
box so `mdat` does not move. If `mdat` does move, every entry in every `stco`
(32-bit) and `co64` (64-bit) table under `trak`/`mdia`/`minf`/`stbl` is shifted
by the signed mdat displacement; overflow/underflow fails safely instead of
wrapping.

# Read pipeline

Read-only inspection (`get`, `validate`, and `scan`) uses positioned reads for
only the metadata-bearing regions: the FLAC metadata chain, the MP3 leading
probe/ID3v2 tag plus the ID3v1 tail, or the M4A `ftyp`/`moov` boxes while
skipping `mdat` by offset. Total audio file size therefore does not
trigger the 512 MiB whole-file input cap; metadata reads are instead capped at
64 MiB so corrupt or pathological metadata remains bounded. Full reads and the
512 MiB cap remain in effect for mutation/discogs duration paths that need them.

# Write pipeline

1. Sibling backup `<file>.bloodtag-backup` (then `-1`, `-2`, … if it exists)
   via file copy.
2. Replace the target through a sibling temp file + atomic rename
   (`std.sys.Fs.write_atomic`).
3. Re-parse the written file and verify requested canonical fields plus
   preserved metadata; mismatch exits 4 (`verify_failed`).

`--dry-run` validates without writing. `--force` or `--no-backup` skips backup
creation; `--force` still validates syntax and fields.

# Rejected rather than rewritten

- ID3v2 extended headers (v2.3/v2.4)
- ID3v2.2 compression, and v2.3/v2.4 frame compression/encryption/grouping
- DRM-protected M4A/MP4 inputs (`M4P`/`sinf`/`drms`/`drmi`)
- Non-FLAC/non-MP3/non-M4A inputs (`unsupported`, exit 3)

# Limitations

- Batch is all-or-nothing at the *validation* stage only; an OS-level write
  failure mid-batch can leave earlier files already replaced (per-file backups
  remain for recovery).
- Picture image bytes are accepted but never emitted in responses (metadata
  only).
- `validate` checks parseability and canonical consistency; it does not prove
  writability.
