# bloodtag usage examples

These examples progress from read-only inspection to advanced batch enrichment. Replace the file names, release IDs, paths, and keys with values for your library.

The command snippets use syntax that works in PowerShell and Bash for simple inline JSON. When an example uses `Get-Content -Raw`, that command is PowerShell-specific; the Bash equivalent is input redirection, shown where relevant.

## 1. Show the CLI help

```powershell
./bloodtag.exe --help
```

Use this to confirm the exact command and flag order supported by the binary.

## 2. Inspect one file without changing it

```powershell
./bloodtag.exe get "music/song.mp3"
```

The JSON response includes canonical `fields`, picture metadata, raw frame/block information, `unsupported` items, `warnings`, `format`, tag `version`, and whether an ID3v1 tag is present.

## 3. Validate a FLAC file before editing

```powershell
./bloodtag.exe validate "music/album/disc1-song.flac"
```

Use `validate` as a preflight check. It performs the same parse/consistency inspection as `get` and never writes to the file.

## 4. Preview a simple metadata patch

```powershell
'{"title":"Blue in Green","artist":"Miles Davis"}' | ./bloodtag.exe set "music/track01.mp3" --dry-run
```

`--dry-run` parses, patches, serializes, and verifies the candidate metadata entirely in memory. The response shows what would be written, but the audio file is unchanged.

## 5. Write basic album metadata

```powershell
'{"title":"Blue in Green","artist":"Miles Davis","album":"Kind of Blue","album_artist":"Miles Davis","genre":"Jazz","date":"1959-08-17"}' | ./bloodtag.exe set "music/track01.mp3"
```

Without `--dry-run`, bloodtag creates a sibling backup such as `track01.mp3.bloodtag-backup`, atomically replaces the file, re-parses it, and verifies the requested fields. Check the response for `"ok": true` and the `backup` path.

You can confirm the final state with:

```powershell
./bloodtag.exe get "music/track01.mp3"
```

## 6. Fix track/disc numbers and clear stale fields

```powershell
'{"track_number":3,"track_total":5,"disc_number":1,"disc_total":2,"year":"1959","clear":["comment","lyrics"]}' | ./bloodtag.exe set "music/track03.flac"
```

Omitted fields are unchanged. Use `clear` for fields that should be removed; JSON `null` is treated the same as omitting the field.

## 7. Replace embedded cover art from an image file

Save this as `cover-patch.json`:

```json
{
  "pictures": [
    {
      "type": 3,
      "mime_type": "image/jpeg",
      "description": "front cover",
      "path": "artwork/front-cover.jpg"
    }
  ]
}
```

Preview it with PowerShell:

```powershell
Get-Content -Raw cover-patch.json | ./bloodtag.exe set "music/track01.mp3" --dry-run
```

or with Bash:

```bash
./bloodtag.exe set "music/track01.mp3" --dry-run < cover-patch.json
```

If the preview looks correct, rerun the same command without `--dry-run`. The `pictures` array replaces the complete embedded-picture list; use `"clear": ["pictures"]` instead if the goal is to remove all artwork.

## 8. Dry-run a small batch of independent edits

Save this as `batch-basic.json`:

```json
{
  "dry_run": true,
  "operations": [
    {
      "file": "music/track01.mp3",
      "patch": {
        "title": "So What",
        "track_number": 1,
        "track_total": 5
      }
    },
    {
      "file": "music/track02.flac",
      "patch": {
        "title": "Freddie Freeloader",
        "track_number": 2,
        "track_total": 5,
        "clear": ["comment"]
      }
    }
  ]
}
```

Run it:

```powershell
./bloodtag.exe batch batch-basic.json
```

Every operation is parsed, patched, serialized, and verified in memory before any write. With `"dry_run": true`, no files are changed. After reviewing the per-file entries in `results`, set `"dry_run": false` and run the same manifest to write the changes with backups.

## 9. Dry-run a Discogs backfill, then pin the chosen release

Set a Discogs personal access token in the environment. In PowerShell:

```powershell
$env:DISCOGS_TOKEN="paste-your-token-here"
```

or in Bash:

```bash
export DISCOGS_TOKEN="paste-your-token-here"
```

First inspect the proposed match without writing:

```powershell
./bloodtag.exe discogs "music/Track 08.mp3" --dry-run
```

Review `discogs.confidence_level`, `discogs.track`, `discogs.filled`, and the ranked `discogs.candidates`. If the best candidate is correct, write by rerunning without `--dry-run`:

```powershell
./bloodtag.exe discogs "music/Track 08.mp3"
```

If a lower-ranked candidate is the correct pressing or release, pin its release ID instead:

```powershell
./bloodtag.exe discogs "music/Track 08.mp3" --release-id 123456 --dry-run
```

After confirming the pinned dry run, remove `--dry-run` to write. Discogs backfill fills empty or placeholder fields only; it does not overwrite existing non-placeholder metadata.

## 10. Run an advanced batch with Discogs, AcoustID, and a secondary recognizer

This example assumes:

- `DISCOGS_TOKEN` is set in the environment.
- `ACOUSTID_API_KEY` is set in the environment.
- Chromaprint's `fpcalc` is installed.
- `tools/shazam_recognizer.py` implements the recognizer stdout JSON contract.
- `python` is on `PATH`.

Save this as `batch-enrich.json`:

```json
{
  "dry_run": true,
  "operations": [
    {
      "file": "music/unknown-rip-01.mp3",
      "patch": {},
      "discogs": true,
      "acoustid": true,
      "recognizer": true
    },
    {
      "file": "music/known-single.flac",
      "patch": {
        "genre": "Soul"
      },
      "discogs": true,
      "discogs_release_id": 123456,
      "acoustid": true
    },
    {
      "file": "music/manual-fix.mp3",
      "patch": {
        "title": "Manual Title",
        "artist": "Manual Artist",
        "track_number": 4,
        "track_total": 10
      }
    }
  ],
  "discogs": {
    "interval_ms": 1100
  },
  "acoustid": {
    "fpcalc": "fpcalc",
    "min_score": 0.8
  },
  "recognizer": {
    "cmd": "python",
    "args": ["tools/shazam_recognizer.py"]
  }
}
```

Run the batch:

```powershell
./bloodtag.exe batch batch-enrich.json
```

Behavior to inspect in the JSON response:

- The first item uses AcoustID fingerprinting, can fall back to the secondary recognizer when AcoustID is absent, missing, or conflicting, and then uses that evidence to seed the Discogs match.
- The second item pins Discogs release `123456`; Discogs fills empty fields first, then the explicit patch wins, so the final genre is `Soul` even if Discogs provides another genre.
- The third item is a normal local patch and performs no network lookup.
- With `"dry_run": true`, all validation and lookup work happens without changing files. Change it to `false` only after checking each result's warnings, Discogs confidence, candidates, and filled fields.

## Response and exit-code reminders

Every command prints exactly one JSON object on stdout. Check `ok` and `error.code` in that object rather than scraping stderr. Exit codes are:

- `0` — success
- `1` — operational or I/O failure
- `2` — invalid JSON or bad request
- `3` — unsupported or unsafe operation
- `4` — post-write verification failed

For real edits, prefer the default safety behavior: dry-run first, let bloodtag create backups, and avoid `--force` or `--no-backup` unless there is a specific reason to bypass those protections.
