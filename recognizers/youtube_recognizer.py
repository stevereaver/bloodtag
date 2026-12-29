"""Zero-download YouTube Topic / Content ID recognizer for bloodtag.

The script searches YouTube metadata without downloading media and only
accepts structured Topic or Content ID results whose duration closely matches
the local audio file. It prints bloodtag's standard recognizer JSON contract.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

try:
    import yt_dlp
except ImportError:  # Optional dependency; keep the stdout contract clean.
    yt_dlp = None

# Resolve Chromaprint's fpcalc portably. FPCALC may point to a custom binary;
# otherwise prefer PATH and still leave a final plain command-name fallback.
FPCALC = os.environ.get("FPCALC") or shutil.which("fpcalc") or "fpcalc"


def get_fpcalc_duration(path: str) -> float:
    """Get audio duration in seconds via fpcalc, or 0.0 when unavailable."""
    try:
        p = subprocess.run(
            [FPCALC, "-json", "-length", "10", path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        if p.returncode != 0:
            return 0.0
        data = json.loads(p.stdout.strip() or "{}")
        return float(data.get("duration") or 0.0)
    except Exception:
        return 0.0


def get_ffprobe_duration(path: str) -> float:
    """Get audio duration in seconds via ffprobe, or 0.0 when unavailable."""
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    try:
        p = subprocess.run(
            [
                ffprobe,
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        if p.returncode != 0:
            return 0.0
        return float(p.stdout.strip().splitlines()[0])
    except Exception:
        return 0.0


def get_local_duration(path: str) -> float:
    """Read local duration with fpcalc, falling back cleanly to ffprobe."""
    duration = get_fpcalc_duration(path)
    if duration > 0.0:
        return duration
    return get_ffprobe_duration(path)


def clean_filename_query(path: str) -> tuple[str, int | None, bool]:
    """Return (clean_query, bpm_or_none, has_artist_sep)."""
    stem = Path(path).stem
    stem = stem.replace("_", " ")
    stem = re.sub(r"\([^)]*\.(?:org|com|net|info|ru)[^)]*\)", "", stem, flags=re.I)
    stem = re.sub(r"\b(?:www\.)?[a-z0-9-]+\.(?:org|com|net|info)\b", "", stem, flags=re.I)
    bpm = None
    m_bpm = re.match(r"^\s*(\d{2,3})\s*[- ]+\s*(?:1[0-2]|[1-9])[abAB]\s*[- ]+\s*(.+)$", stem)
    if m_bpm:
        val = int(m_bpm.group(1))
        if 70 <= val <= 210:
            bpm = val
            stem = m_bpm.group(2)
    else:
        stem = re.sub(r"^\s*(?:[A-Za-z]\d{1,2}|\d{1,3})\s*(?:[-.]\s*|\s+)", "", stem)
    stem = re.sub(r"\(\s*unknown\s+mix\s*\)", "", stem, flags=re.I)
    stem = re.sub(r"\s+", " ", stem).strip(" -")
    has_sep = " - " in stem
    return stem, bpm, has_sep


def parse_topic_description(desc: str) -> dict[str, str]:
    """Parse structured 'Provided to YouTube by ...' Topic descriptions."""
    if not desc or "Provided to YouTube" not in desc:
        return {}
    lines = [l.strip() for l in desc.splitlines() if l.strip()]
    out: dict[str, str] = {}
    for i, line in enumerate(lines):
        if " · " in line and "title" not in out:
            parts = [p.strip() for p in line.split(" · ") if p.strip()]
            if len(parts) >= 2:
                out["title"] = parts[0]
                out["artist"] = ", ".join(parts[1:])
                if i + 1 < len(lines) and not lines[i + 1].startswith(("℗", "Released on:", "Auto-generated")):
                    out["album"] = lines[i + 1]
        m_rel = re.match(r"^Released on:\s*(\d{4}-\d{2}-\d{2}|\d{4})", line)
        if m_rel:
            out["date"] = m_rel.group(1)
            out["year"] = m_rel.group(1)[:4]
        elif "year" not in out:
            m_p = re.search(r"℗\s*(19\d\d|20\d\d)\b", line)
            if m_p:
                out["year"] = m_p.group(1)
    return out


def extract_discogs_ids(desc: str) -> list[tuple[str, int]]:
    if not desc:
        return []
    return [
        (m.group(1).lower(), int(m.group(2)))
        for m in re.finditer(r"discogs\.com/(?:[a-z]{2}/)?(release|master)/(\d+)", desc, flags=re.I)
    ]


def parse_video_metadata(info: dict[str, Any]) -> dict[str, Any]:
    title_raw = (info.get("title") or "").strip()
    desc = info.get("description") or ""
    channel = (info.get("channel") or info.get("uploader") or "").strip()

    topic = parse_topic_description(desc)
    discogs_links = extract_discogs_ids(desc)

    artist = ""
    title = ""
    year = ""
    date = ""
    meta_source = "video_title"

    if topic.get("artist") and topic.get("title"):
        artist = topic["artist"]
        title = topic["title"]
        year = topic.get("year", "")
        date = topic.get("date", year)
        meta_source = "youtube_topic"
    elif info.get("artist") and info.get("track"):
        artist = str(info["artist"]).strip()
        title = str(info["track"]).strip()
        meta_source = "youtube_content_id"
    else:
        cleaned = re.sub(
            r"\s*[\(\[]\s*(?:official\s*(?:music\s*)?(?:video|audio)|hd|hq|4k|lyrics?|vinyl\s*rip|12\"?\s*vinyl|full\s*version)\s*[\)\]]",
            "",
            title_raw,
            flags=re.I,
        ).strip()
        m_yr = re.search(r"[\(\[]\s*(19[5-9]\d|20[0-2]\d)\s*[\)\]]", cleaned)
        if m_yr:
            year = m_yr.group(1)
            cleaned = (cleaned[: m_yr.start()] + cleaned[m_yr.end() :]).strip(" -")
        if " - " in cleaned:
            a, t = cleaned.split(" - ", 1)
            artist, title = a.strip(), t.strip()
        elif " – " in cleaned:
            a, t = cleaned.split(" – ", 1)
            artist, title = a.strip(), t.strip()
        elif channel.endswith(" - Topic"):
            artist = channel[: -len(" - Topic")].strip()
            title = cleaned
            meta_source = "youtube_topic_channel"

    if not year:
        if info.get("release_year"):
            year = str(info["release_year"])
        elif info.get("release_date") and len(str(info["release_date"])) >= 4:
            rd = str(info["release_date"])
            year = rd[:4]
            if len(rd) == 8:
                date = f"{rd[:4]}-{rd[4:6]}-{rd[6:8]}"
        else:
            m_desc_yr = re.search(r"\b(?:Released|Year|℗|©)\s*[:\-]?\s*(19[5-9]\d|20[0-2]\d)\b", desc, flags=re.I)
            if m_desc_yr:
                year = m_desc_yr.group(1)

    if year and not date:
        date = year

    return {
        "artist": artist,
        "title": title,
        "album": "",  # Leave empty so Discogs selects earliest original release year
        "genre": "",
        "year": year,
        "date": date,
        "meta_source": meta_source,
        "discogs_links": discogs_links,
        "video_id": info.get("id") or "",
        "video_title": title_raw,
        "channel": channel,
        "duration": info.get("duration"),
        "url": info.get("webpage_url") or "",
    }


def search_youtube_metadata(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Search YouTube metadata without downloading media."""
    if yt_dlp is None:
        return []
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": False,
        "noplaylist": True,
        "ignoreerrors": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        res = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
        return [e for e in ((res or {}).get("entries") or []) if e]


def recognize_youtube(path: str, debug: bool = False) -> dict[str, Any]:
    """
    Zero-download YouTube metadata recognizer.
    Only trusts structured YouTube Topic / Content ID matches whose duration
    closely matches the local audio file (<= 10s), making it a high-precision fuzzy
    spelling/accent normalizer and release-date lookup for Discogs.
    """
    local_dur = get_local_duration(path)
    query, bpm, has_sep = clean_filename_query(path)
    if not query or not has_sep:
        # Require a structured Artist - Title query when operating metadata-only
        return {"query": query, "skipped": "no Artist - Title query"} if debug else {}

    entries = search_youtube_metadata(query, limit=5)
    candidates = []
    best = None

    for e in entries:
        dur = e.get("duration")
        if dur is None or dur < 45 or dur > 720:
            continue
        dur_diff = abs(float(dur) - local_dur) if local_dur > 0 else 999.0
        parsed = parse_video_metadata(e)
        row = {
            "video_id": parsed["video_id"],
            "channel": parsed["channel"],
            "dur_diff_s": round(dur_diff, 1),
            "meta_source": parsed["meta_source"],
            "artist": parsed["artist"],
            "title": parsed["title"],
            "year": parsed["year"],
            "discogs_links": parsed["discogs_links"],
            "url": parsed["url"],
        }
        candidates.append(row)
        if (
            parsed["meta_source"] in ("youtube_topic", "youtube_content_id")
            and parsed["artist"]
            and parsed["title"]
            and dur_diff <= 10.0
        ):
            if best is None or dur_diff < best[0]:
                best = (dur_diff, parsed)

    result: dict[str, Any] = {}
    if best:
        dur_diff, parsed = best
        conf = 0.90 if dur_diff <= 3.0 else 0.82
        result = {
            "artist": parsed["artist"],
            "title": parsed["title"],
            "album": "",
            "genre": "",
            "year": parsed["year"],
            "date": parsed["date"],
            "confidence": conf,
        }

    if debug:
        return {"query": query, "local_duration_s": round(local_dur, 1), "result": result, "candidates": candidates}
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", nargs="?", help="local audio file to recognize")
    ap.add_argument("--debug", action="store_true", help="print candidate diagnostics")
    args = ap.parse_args()
    if not args.file or not Path(args.file).is_file():
        print("{}")
        return 0
    try:
        out = recognize_youtube(args.file, debug=args.debug)
        print(json.dumps(out, ensure_ascii=False, indent=2 if args.debug else None))
    except Exception as e:
        print(json.dumps({"error": repr(e)}) if args.debug else "{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
