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
- `raw` — summary of raw ID3 frames or FLAC blocks (`id`/`size` pairs).
- `unsupported` — frames/fields that were recognized but not mapped.
- `warnings` — non-fatal parse/consistency notes.
- `format`, `version`, `id3v1` -- detected container details. MP3 version may
  be `"2.2"`, `"2.3"`, or `"2.4"`; ID3v2.2 canonical frames are exposed through
  their modern field/frame equivalents.

Never modifies the file. Use it to inspect state before a `set` or `discogs`
run; [validate](validate.md) is the same parse framed as a preflight check.
