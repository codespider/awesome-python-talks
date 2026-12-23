"""Classify the availability of every URL in the curated dataset.

Network access; run explicitly and never as part of validation, README generation or tests.
Inputs: every URL referenced in data/*.yaml (url, alternative_urls, replaced_by).
Never reads reports/ or archive/. Output: reports/phase1/link-check.json (transient).

    uv run --group linkcheck python scripts/check_links.py                 # check data/, write report
    uv run --group linkcheck python scripts/check_links.py URL [URL ...]   # check given URLs, print only
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest_bookmarks import ROOT, youtube_id  # noqa: E402

DATA = ROOT / "data"
OUTPUT = ROOT / "reports" / "phase1" / "link-check.json"

STATUSES = (
    "available",
    "redirected",
    "removed",
    "private",
    "restricted",
    "temporarily_unavailable",
    "unverified",
)
USER_AGENT = "Mozilla/5.0 (compatible; linkcheck/0.1; +https://docs.python.org/3/library/urllib.request.html)"
TIMEOUT = 20
HOST_INTERVAL = 1.5

# --- pure classification rules (unit-tested) --------------------------------

# Markers of an interstitial bot-check page (not merely a page that mentions captchas somewhere).
CHALLENGE_MARKERS = (
    "<title>just a moment...</title>",
    "<title>attention required! | cloudflare</title>",
    "/cdn-cgi/challenge-platform/",
    "cf-chl-",
    "px-captcha",
    "are you a robot",
)


def classify_http(codes: list[int], redirected: bool = False, body: str = "") -> str:
    """Map HTTP outcome(s) of one URL to a status.

    `codes` holds the final status code of each attempt (0 = network error),
    so a URL is only `removed` when 404/410 is seen on every attempt (at least two).
    """
    if not codes:
        return "unverified"
    last = codes[-1]
    if last == 0:
        return "unverified"
    if 200 <= last < 300:
        lowered = body[:20000].lower()
        if any(marker in lowered for marker in CHALLENGE_MARKERS):
            return "restricted"
        return "redirected" if redirected else "available"
    if last in (404, 410):
        return "removed" if len(codes) >= 2 and all(c in (404, 410) for c in codes) else "unverified"
    if last in (401, 403, 451):
        return "restricted"
    if last == 429 or 500 <= last < 600:
        return "temporarily_unavailable"
    return "unverified"


def classify_ytdlp_error(message: str) -> str:
    """Map a yt-dlp error message to a status. Bot checks never mean removal."""
    m = message.lower()
    if "private video" in m:
        return "private"
    if any(s in m for s in ("confirm your age", "age-restricted", "members-only", "join this channel", "inappropriate")):
        return "restricted"
    if "sign in to confirm" in m or "not a bot" in m:
        return "unverified"
    if "429" in m or "too many requests" in m:
        return "temporarily_unavailable"
    if any(
        s in m
        for s in (
            "has been removed",
            "account associated with this video has been terminated",
            "no longer available",
            "copyright claim",
        )
    ):
        return "removed"
    if any(s in m for s in ("video unavailable", "video is unavailable", "this video is not available")):
        return "removed"
    return "unverified"


def classify_youtube_oembed(code: int) -> str:
    if code == 200:
        return "available"
    if code in (401, 403):
        return "restricted"
    if code == 429 or code >= 500:
        return "temporarily_unavailable"
    return "unverified"  # 404/400 alone is not proof of removal


def same_resource(a: str, b: str) -> bool:
    """True if a redirect target is the same location (scheme/trailing-slash/www changes only)."""
    pa, pb = urlsplit(a), urlsplit(b)
    host = lambda p: p.netloc.lower().removeprefix("www.")  # noqa: E731
    return host(pa) == host(pb) and pa.path.rstrip("/") == pb.path.rstrip("/") and pa.query == pb.query


# --- network ----------------------------------------------------------------

_last_hit: dict[str, float] = {}


def _throttle(url: str) -> None:
    host = urlsplit(url).netloc.lower()
    wait = _last_hit.get(host, 0) + HOST_INTERVAL - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_hit[host] = time.monotonic()


def _get(url: str) -> tuple[int, str, str]:
    """GET url following redirects; return (status, final_url, body). status 0 = network error."""
    _throttle(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(200_000).decode("utf-8", "replace")
            return resp.status, resp.geturl(), body
    except urllib.error.HTTPError as e:
        return e.code, e.geturl() or url, ""
    except Exception as e:  # noqa: BLE001 - any network failure is "unverified"
        return 0, url, f"{type(e).__name__}: {e}"


def check_generic(url: str) -> dict:
    codes, final, body = [], url, ""
    for attempt in range(2):
        code, final, body = _get(url)
        codes.append(code)
        if code in (200, 201, 202, 203, 204, 206, 401, 403, 451):
            break
        if attempt == 0:
            time.sleep(3)
    redirected = not same_resource(url, final)
    status = classify_http(codes, redirected, body)
    if redirected and codes[-1] in (404, 410) and status == "removed":
        evidence = f"redirects to {final}, which returns {codes[-1]}"
    else:
        evidence = f"HTTP {codes}" + (f"; network error {body}" if codes[-1] == 0 else "")
    return {"status": status, "evidence": evidence, "final_url": final if redirected else None}


def check_vimeo(url: str) -> dict:
    code, _, body = _get(f"https://vimeo.com/api/oembed.json?url={quote(url, safe='')}")
    result = {"status": classify_youtube_oembed(code), "evidence": f"vimeo oEmbed HTTP {code}", "final_url": None}
    if code == 200:
        meta = json.loads(body)
        result["metadata"] = {k: meta.get(k) for k in ("title", "author_name", "duration", "upload_date")}
    return result


def check_youtube(url: str) -> dict:
    import yt_dlp

    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True}
    _throttle(url)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        meta = {
            k: info.get(k) for k in ("title", "channel", "channel_url", "uploader", "duration", "upload_date", "availability")
        }
        status = "private" if info.get("availability") == "private" else "available"
        return {"status": status, "evidence": "yt-dlp metadata", "final_url": None, "metadata": meta}
    except Exception as e:  # noqa: BLE001
        message = str(e)
    status = classify_ytdlp_error(message)
    evidence = f"yt-dlp: {message.strip()[:200]}"
    if status == "removed":
        # Corroborate: removal needs both the explicit platform message and an oEmbed 404.
        code, _, _ = _get(f"https://www.youtube.com/oembed?format=json&url={quote(url, safe='')}")
        evidence += f"; oEmbed HTTP {code}"
        if code != 404:
            status = "unverified"
    elif status in ("unverified", "temporarily_unavailable"):
        code, _, body = _get(f"https://www.youtube.com/oembed?format=json&url={quote(url, safe='')}")
        status = classify_youtube_oembed(code)
        evidence += f"; oEmbed HTTP {code}"
        if code == 200:
            meta = json.loads(body)
            return {
                "status": status,
                "evidence": evidence,
                "final_url": None,
                "metadata": {
                    "title": meta.get("title"),
                    "channel": meta.get("author_name"),
                    "channel_url": meta.get("author_url"),
                },
            }
    return {"status": status, "evidence": evidence, "final_url": None}


def check(url: str) -> dict:
    if youtube_id(url):
        return check_youtube(url)
    if urlsplit(url).netloc.lower().removeprefix("www.") == "vimeo.com":
        return check_vimeo(url)
    return check_generic(url)


# --- inputs -----------------------------------------------------------------


def collect_urls() -> list[str]:
    """Every URL referenced by data/*.yaml, in file order, without duplicates."""
    urls: list[str] = []
    if DATA.is_dir():
        import yaml

        for name in ("talks.yaml", "resources.yaml", "excluded.yaml"):
            path = DATA / name
            if not path.exists():
                continue
            for entry in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
                urls.append(entry.get("url"))
                urls.extend(entry.get("alternative_urls") or [])
                urls.append(entry.get("replaced_by"))
    return list(dict.fromkeys(u for u in urls if u))


def run_checks(urls: list[str]) -> dict[str, dict]:
    """Check each URL (and redirect targets), printing progress."""
    results = {}
    for i, url in enumerate(urls, 1):
        res = check(url)
        if res.get("final_url") and res["status"] == "redirected":
            res["final_status"] = check(res["final_url"])["status"]
        results[url] = res
        print(f"[{i}/{len(urls)}] {res['status']:<24} {url}  ({res['evidence'][:90]})", file=sys.stderr, flush=True)
    return results


def write_results(results: dict[str, dict]) -> str:
    """Write the transient link-check output; return the UTC timestamp used."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    OUTPUT.write_text(json.dumps({"checked_at": stamp, "results": results}, indent=2, ensure_ascii=False) + "\n")
    return stamp


def main(argv: list[str]) -> int:
    urls = argv or collect_urls()
    results = run_checks(urls)
    if not argv:
        write_results(results)
        print(f"wrote {OUTPUT.relative_to(ROOT)}")
    counts = {s: sum(r["status"] == s for r in results.values()) for s in STATUSES}
    print({k: v for k, v in counts.items() if v})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
