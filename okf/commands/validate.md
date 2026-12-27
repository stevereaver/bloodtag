---
type: CLI Command
title: bloodtag validate
description: Parse and validate a file without modifying anything; intended as an agent preflight check before writes.
tags: [command, read-only, preflight]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
---

# Synopsis

```
bloodtag validate FILE
```

# Behavior

Runs the same parse and validation as [get](get.md) — canonical fields, raw
summary, unsupported items, warnings, format/version — and returns the response
envelope with `command: "validate"`. It never writes.

Note the limitation: `validate` checks parseability and canonical consistency;
it does not prove that a later write will succeed. Treat a clean `validate` as
a preflight signal, then still use `--dry-run` before real writes.
