"""Hybrid bloodtag recognizer chaining Shazam and YouTube metadata lookup.

Shazam is tried first because it listens to the audio. If it misses, or only
finds a placeholder compilation artist, the zero-download YouTube recognizer
is tried as a duration-checked fallback. Output is bloodtag's standard JSON
stdout contract.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

# Make sibling imports independent of the caller's working directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from shazam_recognizer import recognize_with_fallback as shazam_recognize
from youtube_recognizer import recognize_youtube

PLACEHOLDER_ARTISTS = {
    "",
    "various",
    "various artists",
    "va",
    "v/a",
    "v.a.",
    "v.a",
    "unknown",
    "unknown artist",
    "unknown artists",
}


def is_placeholder_artist(artist: str) -> bool:
    """Return true for compilation/unknown artist placeholders."""
    return (artist or "").strip().lower() in PLACEHOLDER_ARTISTS


def recognize_hybrid(path: str) -> dict[str, Any]:
    """Recognize path, preferring a non-placeholder Shazam artist/title."""
    # Stage 1: Audio-first recognition via Shazam (with 60s DJ-intro clip fallback).
    shazam_hit: dict[str, Any] = {}
    try:
        shazam_hit = asyncio.run(shazam_recognize(path)) or {}
    except Exception:
        shazam_hit = {}

    if shazam_hit.get("artist") and shazam_hit.get("title") and not is_placeholder_artist(shazam_hit["artist"]):
        return shazam_hit

    # Stage 2: Zero-download YouTube Topic / Content ID fallback (duration-verified).
    yt_hit: dict[str, Any] = {}
    try:
        yt_hit = recognize_youtube(path, debug=False) or {}
    except Exception:
        yt_hit = {}

    if yt_hit.get("artist") and yt_hit.get("title") and not is_placeholder_artist(yt_hit["artist"]):
        return yt_hit

    # If Shazam found a real title with a compilation placeholder artist (e.g.
    # "Various Artists"), strip the placeholder artist so bloodtag searches
    # Discogs cleanly by title and prefers a real-artist release.
    if shazam_hit.get("title"):
        out = dict(shazam_hit)
        if is_placeholder_artist(out.get("artist", "")):
            out["artist"] = ""
        return out

    return {}


def main() -> int:
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_file():
        print("{}")
        return 0
    try:
        out = recognize_hybrid(sys.argv[1])
        print(json.dumps(out, ensure_ascii=False))
    except Exception:
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
