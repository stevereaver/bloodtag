---
type: Reference
title: bloodtag exit codes
description: Exit codes 0-4 and the error.code values agents should branch on when a bloodtag command fails.
tags: [contract, exit-codes, errors, reference]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../../README.md
    title: bloodtag README
    author: "human:steve"
---

# Exit codes

| Code | Meaning | Typical `error.code` |
| :---- | :---- | :---- |
| 0 | Success (for `scan`, completed tree scan even if individual files failed) | — |
| 1 | Operational/IO failure | `io_error`, `malformed`, `too_large` |
| 2 | Invalid JSON or request | `invalid_json`, `bad_request` |
| 3 | Unsupported or unsafe operation | `unsupported`, `unsafe` |
| 4 | Post-write verification failed | `verify_failed` |

# Agent guidance

- Branch on the exit code and `error.code` in the JSON response, never on
  stderr text.
- On `verify_failed` (exit 4) the file **was written** but failed re-parse —
  inspect the file before retrying; do not blindly re-run.
- `unsupported` (exit 3) means the input format or a requested feature is not
  handled; see [Audio formats and safety](../internals/formats.md) for what is
  rejected rather than rewritten.
