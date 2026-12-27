# Contract

Machine-readable JSON contracts for agent callers. Canonical JSON Schema
documents live in [schemas/](../../schemas/) at the repo root; the concepts
here describe the semantics around them.

* [Patch object](patch-object.md) - stdin payload for `set`, `patch` in batch items.
* [Batch manifest](batch-manifest.md) - file payload for `batch`.
* [Response envelope](response.md) - the single JSON object on stdout.
* [Exit codes](exit-codes.md) - exit codes and `error.code` values.
