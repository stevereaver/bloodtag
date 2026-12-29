---
okf_version: "0.3"
title: bloodtag
description: Knowledge bundle for the bloodtag CLI, an agent-facing MP3/FLAC/M4A metadata tool written in Blood. Use it for tag inspection, directory scanning/inventory, patching, batch edits, Discogs backfill, JSON contracts, and build/test questions.
---

# Tool

* [bloodtag](bloodtag.md) - Overview of the CLI: purpose, build, commands, safety semantics, and exit codes.

# Commands

* [get](commands/get.md) - Parse a file and return canonical fields, raw frames, warnings, and format info.
* [validate](commands/validate.md) - Read-only preflight check; same parse as `get`.
* [scan](commands/scan.md) - Recursive directory inventory with streaming CSV/JSONL output and aggregate missing-metadata counts.
* [set](commands/set.md) - Apply a JSON patch from stdin with backup, atomic write, and re-parse verification.
* [batch](commands/batch.md) - Apply many `set` operations from a manifest; all-or-nothing at validation.
* [discogs](commands/discogs.md) - Look up a release on Discogs and fill empty fields only.

# Contract

* [Patch object](contract/patch-object.md) - The JSON patch schema accepted by `set` and batch items.
* [Batch manifest](contract/batch-manifest.md) - The JSON manifest schema accepted by `batch`.
* [Response envelope](contract/response.md) - The single JSON object every command prints on stdout.
* [Exit codes](contract/exit-codes.md) - Meaning of exit codes 0-4 and error codes.

# Playbooks

* [Inspect and edit a file](playbooks/inspect-and-edit.md) - Recommended agent workflow for safe tag edits.
* [Discogs backfill](playbooks/discogs-backfill.md) - How release matching, rate limits, and `filled` fields work.

# Internals

* [Module layout](internals/modules.md) - What each `.blood` source file is responsible for.
* [Audio formats and safety](internals/formats.md) - ID3v2/ID3v1, FLAC, and M4A/MP4 iTunes-ilst handling, preservation guarantees, rejections, and limitations.
