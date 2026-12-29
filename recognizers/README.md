# External recognizer plugins

These optional Python scripts implement bloodtag's external recognizer stdout contract. They are not required to build bloodtag or use its normal tag editing commands.

All recognizers print exactly one JSON object on stdout:

```json
{"artist":"Artist","title":"Title","album":"","genre":"Genre","year":"1994","date":"1994","confidence":0.9}
```

Every field is optional, and `{}` means no usable match. The scripts intentionally leave `album` empty: bloodtag can then search Discogs by artist/title and select the earliest original pressing year instead of anchoring the search to a streaming compilation or reissue album name.

## Scripts

- `shazam_recognizer.py` — audio-first recognition through `shazamio`. It first recognizes the input file directly. If that misses, it can extract a 15-second clip starting at 60 seconds with `ffmpeg` as a DJ-intro fallback; when `ffmpeg` is unavailable the fallback is skipped cleanly.
- `youtube_recognizer.py` — zero-download YouTube metadata recognition through `yt-dlp`. It searches metadata only, parses structured YouTube Topic / Content ID entries, and accepts a result only when the YouTube duration closely matches the local file. Local duration is read with Chromaprint `fpcalc` when available, with an automatic `ffprobe` fallback. Because no audio fingerprint is uploaded or downloaded, this is primarily a precise metadata/date normalizer for filenames shaped like `Artist - Title`.
- `hybrid_recognizer.py` — the recommended entry point. It tries Shazam first, falls back to the duration-checked YouTube recognizer, and strips placeholder artists such as `Various Artists`, `VA`, and `Unknown Artist` so Discogs is not anchored to compilation metadata.

## Install

Python 3.10 or newer is recommended. From the repository root:

```sh
pip install -r recognizers/requirements.txt
```

or, equivalently:

```sh
python -m pip install -r recognizers/requirements.txt
```

Optional external tools:

- `ffmpeg` — enables the Shazam 60-second clip fallback. `ffprobe` is commonly installed with it.
- `fpcalc` — preferred fast duration reader for the YouTube recognizer. Set the `FPCALC` environment variable to use a non-PATH installation. If `fpcalc` is missing or fails, `ffprobe` is tried automatically.
- `ffprobe` — cross-platform duration fallback for the YouTube recognizer.

At least one of `fpcalc` or `ffprobe` is needed for duration-verified YouTube matches; if neither is available, the recognizer safely produces no match.

The scripts degrade to `{}` when optional Python packages or tools are absent, when the input file is missing, or when no confident match is found.

## Use with `bloodtag discogs`

The single-file CLI form accepts one executable path and runs it as `CMD FILE`; unlike batch mode it has no separate recognizer argument list. On Windows use the checked-in convenience wrapper, which invokes `python` with the hybrid script:

```bat
bloodtag discogs "E:\Music\Artist - Title.mp3" --dry-run --recognizer-cmd ".\recognizers\hybrid_recognizer.cmd"
```

The wrapper only forwards arguments to `python recognizers/hybrid_recognizer.py`; `python` must be on `PATH` or the wrapper can be adjusted to a full Python executable path.

## Use with `bloodtag batch`

Batch mode directly supports `cmd` plus `args`, so no wrapper is needed:

```json
{
  "operations": [
    {
      "file": "E:/Music/Artist - Title.mp3",
      "discogs": true,
      "recognizer": true
    }
  ],
  "dry_run": true,
  "discogs": { "token": "DISCOGS_TOKEN" },
  "recognizer": {
    "cmd": "python",
    "args": ["recognizers/hybrid_recognizer.py"]
  }
}
```

Save the manifest as `backfill.json` and run:

```bat
bloodtag batch backfill.json
```

On Windows, bloodtag invokes `python` directly through `cmd` + `args`; it does not use a shell. Therefore `python` must resolve on `PATH` (or use a full executable path), script paths are relative to the bloodtag working directory, and shell syntax or environment expansion inside `cmd` is not supported.
