---
type: CLI Command
title: bloodtag get
description: Parse an audio file and return canonical fields, raw metadata summary, unsupported frames/fields, warnings, format/version, and ID3v1 presence. Read-only.
tags: [command, read-only, inspect]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag get FILE
```

# Behavior

Parses the file and returns the [response envelope](../contract/response.md)
with `command: "get"`. The response includes:

- `fields` — canonical metadata (title, artist, album, track/disc numbers,
  date/year, lyrics, etc.). Numeric ID3 genre references such as `(31)` are
  decoded to names, and zero/invalid placeholder years are omitted rather than
  surfaced as canonical years.
- `pictures` — picture metadata only (kind, mime_type, description, dimensions);
  image bytes are never emitted.
- `raw` — summary of raw ID3 frames, FLAC blocks, or M4A iTunes `ilst` atoms (`id`/`size` pairs).
- `unsupported` — frames/fields that were recognized but not mapped.
- `warnings` — non-fatal parse/consistency notes.
- `format`, `version`, `id3v1` -- detected container details. `format` is
  `"mp3"`, `"flac"`, or `"m4a"`. MP3 version may be `"2.2"`, `"2.3"`, or
  `"2.4"`; M4A and FLAC report `version: null` and `id3v1: null`. ID3v2.2
  canonical frames are exposed through their modern field/frame equivalents.
  M4A duration is read from `moov`/`mvhd` for Discogs scoring, while read-only
  inspection skips `mdat` by file offset.

Never modifies the file. Use it to inspect state before a `set` or `discogs`
run; [validate](validate.md) is the same parse framed as a preflight check.
