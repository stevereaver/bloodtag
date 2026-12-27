# Commands

Each command takes a file path (or manifest path for `batch`) and prints exactly
one JSON object on stdout. Diagnostics go to stderr. Exit codes are defined in
[exit codes](../contract/exit-codes.md).

* [get](get.md) - Read-only metadata dump.
* [validate](validate.md) - Read-only preflight validation.
* [set](set.md) - Patch one file from a JSON patch on stdin.
* [batch](batch.md) - Patch many files from a JSON manifest.
* [discogs](discogs.md) - Discogs release lookup and empty-field backfill.
