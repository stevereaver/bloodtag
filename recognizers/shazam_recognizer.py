"""Shazam audio recognizer for bloodtag.

Prints one JSON object on stdout using bloodtag's external recognizer
contract. When the full-file pass fails, a short clip starting at 60 seconds
can be tried as a fallback for tracks with long DJ intros. That fallback is
skipped cleanly when ffmpeg is not installed.
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

try:
    from shazamio import Shazam
except ImportError:  # Optional dependency; keep the stdout contract clean.
    Shazam = None


def parse_track(data: dict) -> dict:
    """Convert a shazamio response into bloodtag's recognizer JSON shape."""
    track = data.get("track") or {}
    artist = track.get("subtitle") or ""
    title = track.get("title") or ""
    if not artist and not title:
        return {}
    year = ""
    genre = (track.get("genres") or {}).get("primary") or ""
    for sec in track.get("sections") or []:
        for meta in sec.get("metadata") or []:
            mtitle = meta.get("title")
            mtext = (meta.get("text") or "").strip()
            if mtitle == "Released" and mtext and not year:
                m = re.search(r"\b(19\d\d|20\d\d)\b", mtext)
                if m:
                    year = m.group(1)
    # Omit Shazam's streaming/compilation album name so Discogs searches by
    # artist + title and selects the earliest original pressing year.
    return {
        "artist": artist,
        "title": title,
        "album": "",
        "genre": genre,
        "year": year,
        "date": year,
        "confidence": 0.95,
    }


async def recognize_with_fallback(path: str) -> dict:
    """Recognize path with Shazam, optionally retrying a 15s clip at 60s."""
    if Shazam is None:
        return {}

    shazam = Shazam()
    # First try full file (shazamio's default middle/intro sampling).
    data = await shazam.recognize(path)
    out = parse_track(data)
    if out:
        return out

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {}

    # Fallback: try a 15s clip at 60s in case the track has a long DJ intro.
    fd, tmp = tempfile.mkstemp(suffix=".wav", prefix="shaz_clip_")
    os.close(fd)
    try:
        try:
            res = subprocess.run(
                [ffmpeg, "-y", "-v", "error", "-ss", "60", "-t", "15", "-i", path, "-vn", "-ac", "1", "-ar", "16000", tmp],
                capture_output=True,
            )
        except OSError:
            return {}
        if res.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 4096:
            await asyncio.sleep(1.0)
            data2 = await shazam.recognize(tmp)
            out = parse_track(data2)
            if out:
                return out
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return {}


def main() -> int:
    if len(sys.argv) < 2 or not os.path.isfile(sys.argv[1]):
        print("{}")
        return 0
    try:
        out = asyncio.run(recognize_with_fallback(sys.argv[1]))
        print(json.dumps(out, ensure_ascii=False))
    except Exception:
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
