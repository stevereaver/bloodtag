---
type: Reference
title: Audio formats and safety semantics
description: How bloodtag reads and writes MP3 (ID3v2.3/v2.4, ID3v1) and FLAC (Vorbis comments, picture blocks), what it preserves byte-for-byte, what it rejects, and known limitations.
tags: [internals, formats, id3, flac, safety, limitations]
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

- Reads ID3v2.3 and ID3v2.4; output tags are normalized to **ID3v2.4 UTF-8**.
- Audio bytes, the ID3v1 trailer, and unrecognized ID3 frames are preserved
  byte-for-byte. ID3v1 is synchronized only when already present; it is never
  created. ID3v1-only files are still editable — a new ID3v2.4 tag is
  prepended.

# FLAC

- `STREAMINFO`, padding, seektable, application, cuesheet, and reserved blocks
  are preserved; Vorbis comment and picture blocks are rewritten.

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

- ID3v2 extended headers
- Unsynchronisation
- Frame compression/encryption/grouping
- Non-FLAC/non-MP3 inputs (`unsupported`, exit 3)

# Limitations

- Batch is all-or-nothing at the *validation* stage only; an OS-level write
  failure mid-batch can leave earlier files already replaced (per-file backups
  remain for recovery).
- Picture image bytes are accepted but never emitted in responses (metadata
  only).
- `validate` checks parseability and canonical consistency; it does not prove
  writability.
