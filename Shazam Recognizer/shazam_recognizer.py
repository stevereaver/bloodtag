import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from shazamio import Shazam


def parse_track(data: dict) -> dict:
    track = data.get("track") or {}
    artist = track.get("subtitle") or ""
    title = track.get("title") or ""
    if not artist and not title:
        return {}
    album = ""
    year = ""
    genre = (track.get("genres") or {}).get("primary") or ""
    for sec in track.get("sections") or []:
        for meta in sec.get("metadata") or []:
            mtitle = meta.get("title")
            mtext = (meta.get("text") or "").strip()
            if mtitle == "Album" and mtext and not album:
                album = mtext
            elif mtitle == "Released" and mtext and not year:
                m = re.search(r"\b(19\d\d|20\d\d)\b", mtext)
                if m:
                    year = m.group(1)
    # Omit Shazam's streaming/compilation album name so Discogs searches by
    # artist + title and selects the earliest original pressing year.
    out = {
        "artist": artist,
        "title": title,
        "album": "",
        "genre": genre,
        "year": year,
        "date": year,
        "confidence": 0.95,
    }
    return out


async def recognize_with_fallback(path: str) -> dict:
    shazam = Shazam()
    # First try full file (shazamio's default middle/intro sampling)
    data = await shazam.recognize(path)
    out = parse_track(data)
    if out:
        return out
    # Fallback: try a 15s clip at 60s in case the track has a long DJ drum intro
    fd, tmp = tempfile.mkstemp(suffix=".mp3", prefix="shaz_clip_")
    os.close(fd)
    try:
        res = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", "60", "-t", "15", "-i", path, "-vn", "-c:a", "copy", tmp],
            capture_output=True,
        )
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
    if len(sys.argv) < 2:
        print("{}")
        return 0
    try:
        out = asyncio.run(recognize_with_fallback(sys.argv[1]))
        print(json.dumps(out))
    except Exception:
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
