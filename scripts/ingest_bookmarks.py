"""Extract, clean and canonicalise the original Chrome bookmark export.

Reads only the sanitised 2017 export in archive/2017/ (book_marks.html, extracted_links.html).
Writes reports/phase1/inventory.json for human inspection; nothing reads it back.

    uv run python scripts/ingest_bookmarks.py
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive" / "2017"
BOOKMARKS = ARCHIVE / "book_marks.html"
EXTRACTED = ARCHIVE / "extracted_links.html"
INVENTORY = ROOT / "reports" / "phase1" / "inventory.json"

# --- titles -----------------------------------------------------------------

_NOTIFICATION_PREFIX = re.compile(r"^\(\d+\)\s+")
_PLATFORM_PREFIXES = ("PyVideo.org · ",)
_PLATFORM_SUFFIXES = (
    " - YouTube",
    " on Vimeo",
    " - O'Reilly Media",
    " : Free Download & Streaming : Internet Archive",
    " : Internet Archive",
    " – Medium",
    " - Full Stack Python",
)


def clean_title(raw: str) -> str:
    """Decode entities, drop notification counters and platform affixes, squash whitespace."""
    title = html.unescape(raw)
    title = re.sub(r"\s+", " ", title).strip()
    title = _NOTIFICATION_PREFIX.sub("", title)
    for prefix in _PLATFORM_PREFIXES:
        if title.startswith(prefix):
            title = title[len(prefix) :]
    for suffix in _PLATFORM_SUFFIXES:
        if title.endswith(suffix):
            title = title[: -len(suffix)]
    return title.strip()


# --- URLs -------------------------------------------------------------------

TRACKING_PARAMS = {"imm_mid", "cmp", "fbclid", "gclid"}
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
YOUTUBE_CONTEXT_PARAMS = {"list", "index", "t", "feature"}
HTTPS_HOSTS = {"pyvideo.org", "www.pyvideo.org"}
HTTPS_HOST_SUFFIXES = (".readthedocs.io",)


def _is_tracking(key: str) -> bool:
    return key in TRACKING_PARAMS or key.startswith("utm_")


def youtube_id(url: str) -> str | None:
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host not in YOUTUBE_HOSTS:
        return None
    if host == "youtu.be":
        return parts.path.lstrip("/") or None
    if parts.path == "/watch":
        return dict(parse_qsl(parts.query)).get("v")
    return None


def canonical_url(url: str) -> str:
    """Canonical identity URL: YouTube by video id, no tracking/playlist params, no fragment."""
    vid = youtube_id(url)
    if vid:
        return f"https://www.youtube.com/watch?v={vid}"
    parts = urlsplit(url.strip())
    host = parts.netloc.lower()
    scheme = parts.scheme.lower()
    if scheme == "http" and (host in HTTPS_HOSTS or host.endswith(HTTPS_HOST_SUFFIXES)):
        scheme = "https"
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not _is_tracking(k)]
    if host in YOUTUBE_HOSTS:
        query = [(k, v) for k, v in query if k not in YOUTUBE_CONTEXT_PARAMS]
    return urlunsplit((scheme, host, parts.path, urlencode(query), ""))


def platform(url: str) -> str:
    host = urlsplit(url).netloc.lower().removeprefix("www.")
    return {
        "youtube.com": "youtube",
        "youtu.be": "youtube",
        "vimeo.com": "vimeo",
        "pyvideo.org": "pyvideo",
        "archive.org": "archive.org",
        "github.com": "github",
    }.get(host, host)


# --- extraction -------------------------------------------------------------


def _anchors(path: Path):
    from bs4 import BeautifulSoup  # lazy: only the 2017 archive tools need it

    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser").find_all("a")


def load_bookmarks(bookmarks: Path = BOOKMARKS) -> list[dict]:
    """One record per anchor in the original export, in document order."""
    records = []
    for index, a in enumerate(_anchors(bookmarks)):
        raw_url = a.get("href", "")
        raw_title = a.get_text()
        canon = canonical_url(raw_url)
        records.append(
            {
                "index": index,
                "raw_url": raw_url,
                "raw_title": raw_title,
                "title": clean_title(raw_title),
                "url": canon,
                "platform": platform(canon),
                "youtube_id": youtube_id(canon),
            }
        )
    return records


def cross_check(records: list[dict], extracted: Path = EXTRACTED) -> list[str]:
    """Compare against the notebook's derived file; return human-readable mismatches."""
    problems = []
    derived = _anchors(extracted)
    if len(derived) != len(records):
        problems.append(f"count: book_marks.html={len(records)} extracted_links.html={len(derived)}")
    for rec, a in zip(records, derived, strict=False):  # length mismatch reported above
        m = re.match(r"^\s*(\d+)\s+(.*)$", a.get_text(), re.S)
        idx, text = (int(m.group(1)), m.group(2)) if m else (None, a.get_text())
        if idx != rec["index"]:
            problems.append(f"#{rec['index']}: index {idx}")
        if a.get("href") != rec["raw_url"]:
            problems.append(f"#{rec['index']}: href {a.get('href')!r} != {rec['raw_url']!r}")
        if text.strip() != rec["raw_title"].strip():
            problems.append(f"#{rec['index']}: title {text.strip()!r} != {rec['raw_title'].strip()!r}")
    return problems


def duplicate_groups(records: list[dict]) -> dict[str, list[int]]:
    """Canonical URL -> source indices, only for URLs bookmarked more than once."""
    groups: dict[str, list[int]] = {}
    for rec in records:
        groups.setdefault(rec["url"], []).append(rec["index"])
    return {url: idx for url, idx in groups.items() if len(idx) > 1}


def main() -> int:
    records = load_bookmarks()
    problems = cross_check(records)
    dups = duplicate_groups(records)
    for rec in records:
        rec["group"] = min(dups.get(rec["url"], [rec["index"]]))
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(records)} records, {len({r['url'] for r in records})} unique canonical URLs")
    print(f"{len(problems)} mismatches against {EXTRACTED.name}")
    for p in problems:
        print("  ", p)
    for url, idx in dups.items():
        print(f"duplicate URL {url}: indices {idx}")
    print(f"wrote {INVENTORY.relative_to(ROOT)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
