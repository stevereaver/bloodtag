---
type: CLI Command
title: bloodtag scan
description: Walk a directory tree in one process, optionally stream CSV/JSONL inventory rows, and print one aggregate JSON summary on stdout.
tags: [command, scan, inventory, csv, jsonl, read-only]
generated: { by: devin/swe-2.1-medium, at: "2026-12-29T00:00:00Z" }
---

# Synopsis

```
bloodtag scan DIR [--no-recursive] [--all-audio] [--missing-only]
                  [--csv FILE] [--jsonl FILE] [--limit N] [--progress]
```

# Behavior

Recursively inventories `.mp3`, `.flac`, and `.m4a` files by default, using the same
positioned metadata reader as `get`/`validate`. Directory traversal skips
`$RECYCLE.BIN`, `System Volume Information`, `found.000`, and `.git`
case-insensitively. Large audio files are not rejected merely because total
file size exceeds 512 MiB; only metadata bytes read are bounded (at most 64 MiB).

- `--no-recursive` scans only immediate children of `DIR`.
- `--all-audio` also includes `.wav`, `.aif`, `.aiff`, `.wma`, `.ogg`,
  `.opus`, and `.aac` candidates. They are reported as unsupported-container
  rows/errors rather than silently omitted. `.m4a` is supported and scanned by
  default.
- `--missing-only` writes `--csv`/`--jsonl` rows only for successfully parsed
  files missing artist, title, year, or genre. `Other`, `Unknown`, `None`,
  empty, and URL/domain spam genres count as missing. Summary counters still
  describe every scanned candidate.
- `--limit N` stops after scanning N candidate audio files.
- `--progress` emits progress lines to stderr; stdout is still exactly one JSON
  object.

A completed scan exits 0 even if individual files are corrupt or unsupported.
Bad arguments exit 2. An unreadable root directory or an output file that
cannot be written exits 1.

# Inventory outputs

CSV output is UTF-8 with BOM and RFC 4180 escaping. Columns:

```text
full_path,rel_path,subfolder,filename,ext,size_bytes,ok,format,version,id3v1,artist,title,album,album_artist,composer,genre,year,date,track_number,track_total,disc_number,disc_total,comment,pictures_count,unsupported,warnings,error_code,error_message
```

JSONL output contains one compact object per scanned file: the normal successful
tag response (`TagOk`) or the normal error response (`ErrOut`). Rows are written
incrementally as files are scanned; the scanner does not buffer the library's
full tag objects before writing.

# Summary

See [response envelope](../contract/response.md) for the summary object. Key
agent fields are `total_files`, `scanned_ok`, `failed`, `written_rows`,
`formats`, `missing`, `errors`, `csv`, and `jsonl`.
