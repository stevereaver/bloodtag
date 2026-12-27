---
type: CLI Command
title: bloodtag set
description: Read a JSON patch object from stdin, apply it to one audio file, write safely (backup + atomic rename), re-parse and verify, and return the resulting metadata.
tags: [command, write, patch]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag set FILE [--dry-run] [--force] [--no-backup]
```

The patch JSON object is read from **stdin**, not from an argument. See the
[patch object](../contract/patch-object.md) contract.

# Behavior

1. Parses the file and applies the patch (omitted fields unchanged; `clear`
   removes fields).
2. Serializes, backs up to `<file>.bloodtag-backup` (then `-1`, `-2`, …), and
   writes via sibling temp file + atomic rename.
3. Re-parses the written file and verifies the requested fields and preserved
   metadata; a mismatch exits 4 (`verify_failed`).
4. Returns the resulting metadata in the response envelope with
   `command: "set"`, plus `backup` and `dry_run`.

# Flags

- `--dry-run` — validate and return the planned result without writing.
- `--force` — skip backup creation; still validates syntax and fields.
- `--no-backup` — skip backup creation.

Unknown patch fields are rejected with `invalid_json` (exit 2). See
[safety semantics](../internals/formats.md) for what is preserved and what is
refused rather than rewritten.
