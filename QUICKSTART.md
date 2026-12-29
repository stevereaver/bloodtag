# bloodtag quickstart

This is the shortest safe path from a fresh checkout to inspecting, editing, scanning, and enriching audio metadata. For the complete contract and advanced options, see [README.md](README.md) and [EXAMPLE.md](EXAMPLE.md).

`bloodtag` supports MP3 (ID3v2), FLAC (Vorbis comments), and M4A/MP4 (iTunes atoms). Every command prints exactly one JSON object on stdout; diagnostics go to stderr.

## 1. Get a working binary

Prerequisites: Windows, plus the Blood compiler, Clang 16+, and MSVC/Windows SDK libraries if you need to build rather than use the checked-in binary.

From the repository root, either use the existing `bloodtag.exe` or build it:

```powershell
blood build
```

If Clang is installed but not on `PATH`, point Blood at it (adjust this example for your LLVM installation):

```powershell
$env:BLOOD_CC="$env:LOCALAPPDATA\llvm\clang+llvm-21.1.8-x86_64-pc-windows-msvc\bin\clang.exe"
blood build
```

Confirm the CLI is runnable:

```powershell
./bloodtag.exe --help
```

The examples below assume you run commands from the repository root in PowerShell. If `bloodtag.exe` is elsewhere or on `PATH`, adjust the program path. Replace the `C:\Music\...` paths with real files from your library.

## 2. Inspect one file without changing it

```powershell
./bloodtag.exe validate "C:\Music\example.mp3"
./bloodtag.exe get "C:\Music\example.mp3"
```

- `validate` is the preflight parse/consistency check.
- `get` returns canonical fields, picture metadata, format/version, warnings, unsupported frames, and raw tag details.
- Both commands are read-only.

A successful response starts with `"ok": true`. Check that field instead of scraping stderr.

## 3. Inventory a music folder

```powershell
./bloodtag.exe scan "C:\Music" --csv library.csv --jsonl library.jsonl --progress
```

To list only files missing artist, title, year, or genre:

```powershell
./bloodtag.exe scan "C:\Music" --missing-only --csv missing.csv
```

Useful variations:

```powershell
./bloodtag.exe scan "C:\Music" --no-recursive
./bloodtag.exe scan "C:\Music" --limit 100 --progress
./bloodtag.exe scan "C:\Music" --all-audio
```

A scan can exit successfully even when some files are corrupt or unsupported; inspect `failed`, `errors`, `missing`, and `formats` in the JSON summary.

## 4. Preview a metadata edit

`set` reads a JSON patch from stdin. Always dry-run the first edit:

```powershell
'{"title":"Blue in Green","artist":"Miles Davis","album":"Kind of Blue","genre":"Jazz","year":"1959"}' | ./bloodtag.exe set "C:\Music\track01.mp3" --dry-run
```

Review the returned fields. Nothing has been written yet.

## 5. Write the edit safely

When the dry run looks correct, remove `--dry-run`:

```powershell
'{"title":"Blue in Green","artist":"Miles Davis","album":"Kind of Blue","genre":"Jazz","year":"1959"}' | ./bloodtag.exe set "C:\Music\track01.mp3"
```

By default, bloodtag:

1. creates a sibling backup such as `track01.mp3.bloodtag-backup`,
2. atomically replaces the audio file,
3. re-parses the result, and
4. verifies the requested metadata.

Confirm the final state:

```powershell
./bloodtag.exe get "C:\Music\track01.mp3"
```

Omitted patch fields are unchanged. To delete a field, use `clear`:

```powershell
'{"genre":"Jazz","clear":["comment","lyrics"]}' | ./bloodtag.exe set "C:\Music\track01.mp3" --dry-run
```

## 6. Try Discogs backfill

Discogs backfill fills empty or placeholder fields only; it does not overwrite good existing metadata.

Set a personal access token first (Discogs → Settings → Developers):

```powershell
$env:DISCOGS_TOKEN="paste-your-token-here"
```

Preview the match:

```powershell
./bloodtag.exe discogs "C:\Music\Track 08.mp3" --dry-run
```

Review `discogs.confidence_level`, `discogs.track`, `discogs.filled`, and `discogs.candidates`. If the match is correct, write it:

```powershell
./bloodtag.exe discogs "C:\Music\Track 08.mp3"
```

If a lower-ranked candidate is the right release, pin its release ID and preview again:

```powershell
./bloodtag.exe discogs "C:\Music\Track 08.mp3" --release-id 123456 --dry-run
```

For files with missing or ambiguous tags, add AcoustID evidence if `fpcalc` is installed and you have an API key:

```powershell
$env:ACOUSTID_API_KEY="paste-your-key-here"
./bloodtag.exe discogs "C:\Music\Track 08.mp3" --acoustid --dry-run
```

Do not parallelize Discogs lookups; the CLI rate-gates requests, and Discogs allows 60 requests per minute.

## 7. Run several edits as a batch

Save this as `quickstart-batch.json`:

```json
{
  "dry_run": true,
  "operations": [
    {
      "file": "C:\Music\track01.mp3",
      "patch": {
        "title": "So What",
        "artist": "Miles Davis",
        "track_number": 1,
        "track_total": 5
      }
    },
    {
      "file": "C:\Music\track02.flac",
      "patch": {
        "title": "Freddie Freeloader",
        "track_number": 2,
        "track_total": 5
      }
    }
  ]
}
```

Run it:

```powershell
./bloodtag.exe batch quickstart-batch.json
```

All operations are validated in memory before any write. Because `dry_run` is true, no files change. After reviewing `results`, edit the manifest to `"dry_run": false` and run the same command to write the changes with backups.

## 8. Understand failures quickly

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | success |
| 1 | operational or I/O failure |
| 2 | invalid JSON or bad request |
| 3 | unsupported or unsafe operation |
| 4 | post-write verification failed |

Common first checks:

- Quote paths containing spaces.
- Inspect `ok`, `error.code`, `error.message`, and `warnings` in the stdout JSON.
- Use `--dry-run` before every new write workflow.
- Keep the default backups; avoid `--force` and `--no-backup` unless you intentionally need them.
- On exit 4, the file may have been written but failed re-parse verification; inspect the file and backup before retrying.

## Next steps

- [EXAMPLE.md](EXAMPLE.md) — copyable examples, including cover art and advanced AcoustID/recognizer batches.
- [README.md](README.md) — full JSON contract, scan output columns, Discogs scoring behavior, safety semantics, and limitations.
