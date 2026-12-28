---
type: CLI Command
title: bloodtag batch
description: Read a manifest JSON file describing multiple set operations; every operation is validated in memory before any write (all-or-nothing at the validation stage).
tags: [command, write, batch]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag batch MANIFEST
```

The manifest is a JSON file; see the [batch manifest](../contract/batch-manifest.md)
contract. Manifest-level `dry_run`, `force`, and `no_backup` apply to all
operations, and manifest-level `discogs`/`acoustid`/`recognizer` blocks supply
tokens, rate intervals, optional Discogs genre/style/year search filters,
AcoustID settings, and the secondary recognizer command
for items with `"discogs": true` / `"acoustid": true` (plus optional per-item
`discogs_release_id` pins, `recognizer` enable/disable overrides, and
optional `sibling_hints`/`filename_hints` defaults and per-item overrides, plus top-level recursive `sibling_dirs`).

# Behavior

Every operation is parsed, patched, serialized, and verified **in memory**
before any file is written. If any operation fails validation, nothing is
written.

Caveat: all-or-nothing applies only at the validation stage. If an OS-level
write fails mid-batch, earlier files may already be replaced; the error
response identifies the failing file and per-file backups remain available for
recovery.

The response envelope has `command: "batch"` and a `results` array containing
one per-file response per operation.

Recommended agent flow: run the manifest with `"dry_run": true` on a sample
first, then the real run. See [Inspect and edit a file](../playbooks/inspect-and-edit.md).
