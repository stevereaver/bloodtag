---
type: CLI Tool
title: bloodtag
description: Windows command-line tool, written in Blood, that lets AI agents inspect, validate, and edit metadata on MP3 (ID3v2.2/v2.3/v2.4), FLAC (Vorbis comments + picture blocks), and M4A/MP4 audio (ISO BMFF iTunes ilst atoms) files. Every command prints one JSON object on stdout.
resource: ../bloodtag.exe
tags: [cli, audio, metadata, agent-tooling, blood]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../README.md
    title: bloodtag README
    author: "human:steve"
  - id: skill
    resource: ../.devin/skills/bloodtag/SKILL.md
    title: bloodtag agent skill
    author: "human:steve"
---

# Overview

`bloodtag` is built for agent use: stdin/manifest in, one JSON object out on
stdout, diagnostics on stderr, and machine-readable error codes. It is
developed against `blood` 0.0.24 on Windows x86_64; the package entry point is
`bloodtag.main` in [package.blood](../package.blood).

# Build and test

- `blood build` produces `bloodtag.exe` at the repo root. It needs Clang 16+ and
  MSVC/Windows SDK libraries for linking. On this machine LLVM 21.1.8 lives at
  `%LOCALAPPDATA%\llvm\clang+llvm-21.1.8-x86_64-pc-windows-msvc`; build with
  `BLOOD_CC=<that>\bin\clang.exe blood build`.
- `blood check` and `blood test --engine vm` run without a C toolchain; the VM
  engine runs the unit tests in [bloodtag_tests.blood](../bloodtag_tests.blood).
- The Discogs stub test (`dg_lookup`) needs host services and is refused on the
  VM; run the full suite with `BLOOD_CC=<that>\bin\clang.exe blood test`.

# Commands

| Command | Purpose |
| :---- | :---- |
| [get](commands/get.md) | Parse and report metadata without modifying. |
| [validate](commands/validate.md) | Same parse as `get`; intended as an agent preflight check. |
| [scan](commands/scan.md) | Walk a directory tree, stream CSV/JSONL inventory rows, summarize formats/missing fields/errors. |
| [set](commands/set.md) | Apply a JSON patch from stdin; backup, atomic write, verify. |
| [batch](commands/batch.md) | Apply many operations from a manifest; validate-all before write. |
| [discogs](commands/discogs.md) | Fill empty fields from a Discogs release match. |

# Contract and safety

- Input contracts: [patch object](contract/patch-object.md),
  [batch manifest](contract/batch-manifest.md).
- Output contract: [response envelope](contract/response.md) and
  [exit codes](contract/exit-codes.md). Schemas for agents live in
  [schemas/](../schemas/) at the repo root.
- Writes default to a sibling backup `<file>.bloodtag-backup` plus an atomic
  rename, then a re-parse verification (exit 4 on mismatch). `--dry-run`,
  `--force`, and `--no-backup` modify this. MP3 output is ID3v2.4 UTF-8;
  ID3v2.2 input is read/upgraded, with unmappable three-character frames
  dropped only after being reported. MP3 parsing accepts up to 64 KiB of
  leading zero padding before an ID3/MPEG sync, decodes numeric ID3 genre
  references, and normalizes zero/invalid years away rather than failing
  verification. M4A/MP4 writes preserve `mdat` and unknown iTunes `ilst` atoms, resize faststart `free` padding or adjust `stco`/`co64` chunk offsets when `mdat` moves, and reject DRM-protected files. See [Audio formats and safety](internals/formats.md).
