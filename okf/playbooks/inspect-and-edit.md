---
type: Playbook
title: Inspect and edit an audio file
description: Recommended agent workflow for safe bloodtag edits — validate, dry-run, write, verify — for single files and batches.
tags: [playbook, workflow, agent]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: skill
    resource: ../../.devin/skills/bloodtag/SKILL.md
    title: bloodtag agent skill
    author: "human:steve"
---

# Workflow

1. **Inspect.** Run [validate](../commands/validate.md) (or
   [get](../commands/get.md)) on the file. Review `fields`, `warnings`,
   `unsupported`, and `format`/`version` before planning changes.
2. **Dry-run the write.** For a [set](../commands/set.md), pipe the patch and
   add `--dry-run`. For [discogs](../commands/discogs.md), run with
   `--dry-run` and check the `discogs` match block — right release? sensible
   `filled` list?
3. **Write.** Re-run without `--dry-run`. Backups are automatic
   (`<file>.bloodtag-backup`); use `--force`/`--no-backup` only if the user
   asks.
4. **Bulk work.** Generate a [batch manifest](../contract/batch-manifest.md)
   and run [batch](../commands/batch.md) — always `"dry_run": true` first on a
   sample.
5. **Check the result.** Read `ok`/`error.code` from the JSON response; do not
   scrape stderr. On `verify_failed` (exit 4) the file was written but failed
   re-parse — inspect before retrying.

# Rules that must not be bypassed

- Default writes create a sibling backup, then atomic-rename the target.
- MP3 audio bytes, ID3v1 trailer, and unknown v2.3/v2.4 frames are preserved
  byte-for-byte; FLAC non-comment blocks are preserved. ID3v2.2 input upgrades
  to v2.4 on write; unmappable three-character frames are reported and dropped
  with a warning rather than emitted corruptly.
- ID3v2 unsynchronisation is decoded (tag-level on v2.2/v2.3, per-frame on
  v2.4) and rewrites emit clean non-unsynchronised v2.4.
- M4A `mdat` audio and unknown `ilst` atoms are preserved; faststart rewrites
  resize adjacent free padding or adjust every `stco`/`co64` chunk offset by
  the exact audio displacement. DRM-protected M4A is rejected.
- Rejected rather than rewritten: ID3v2 extended headers,
  compressed/encrypted/grouped frames. Non-MP3/FLAC/M4A inputs error `unsupported`.
- Output MP3 tags normalize to ID3v2.4 UTF-8 (including v2.2/v2.3 upgrades).
