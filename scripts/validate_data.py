"""Validate data/*.yaml: schema, consistency and duplicate detection.

Default mode reads only data/ (offline; never reads reports/ or archive/).
--reconcile-bookmarks additionally checks that every bookmark in the sanitised
2017 export (archive/2017/book_marks.html) is accounted for in data/.

    uv run python scripts/validate_data.py
    uv run python scripts/validate_data.py --reconcile-bookmarks
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

CATEGORIES = (
    "Python Fundamentals and Idioms",
    "Python Internals",
    "Advanced Python",
    "Software Design and Architecture",
    "Concurrency and Parallelism",
    "Performance Engineering",
    "Testing and Code Quality",
    "Web Development",
    "Data Engineering and Data Science",
    "Packaging and Deployment",
    "Engineering Practices",
    "Keynotes",
)
RESOURCE_TYPES = ("article", "book", "documentation", "repository", "curated-list", "discussion")

TALK_KEYS = ("title", "speakers", "event", "year", "duration_seconds", "category", "tags", "url", "alternative_urls")
RESOURCE_KEYS = ("title", "type", "authors", "tags", "url")
EXCLUDED_KEYS = ("url", "reason", "replaced_by")

TAG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
URL_RE = re.compile(r"^https?://[^\s/]+\.[^\s]+$")


class DataError(ValueError):
    """The input data is unusable (as opposed to a programming error, which is never caught)."""


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _parse_yaml(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        where = _display_path(path)
        mark = getattr(e, "problem_mark", None)
        if mark is not None:
            where += f":{mark.line + 1}:{mark.column + 1}"
        problem = getattr(e, "problem", None) or str(e)
        raise DataError(f"{where}: invalid YAML: {problem}") from None


def load_data(data_dir: Path = DATA) -> dict[str, list]:
    """Parse the data files. Raises DataError if a file is not valid YAML."""
    out = {}
    for name in ("talks", "resources", "excluded"):
        path = data_dir / f"{name}.yaml"
        out[name] = _parse_yaml(path) if path.exists() else None
    return out


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _is_str_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def _check_keys(where: str, entry, keys: tuple[str, ...], ordered: bool) -> list[str]:
    if not isinstance(entry, dict):
        return [f"{where}: entry is not a mapping"]
    actual = tuple(entry)
    if set(actual) != set(keys):
        missing = [k for k in keys if k not in entry]
        extra = [k for k in actual if k not in keys]
        return [f"{where}: keys mismatch (missing {missing}, unexpected {extra})"]
    if ordered and actual != keys:
        return [f"{where}: keys out of order {list(actual)}"]
    return []


def _check_tags(where: str, tags, category: str | None = None) -> list[str]:
    if not _is_str_list(tags):
        return [f"{where}: tags must be a list of strings"]
    errors = [f"{where}: tag {t!r} is not lowercase kebab-case" for t in tags if not TAG_RE.match(t)]
    if len(set(tags)) != len(tags):
        errors.append(f"{where}: duplicate tags")
    if category and _slug(category) in tags:
        errors.append(f"{where}: tag {_slug(category)!r} repeats the category")
    return errors


def _check_url(where: str, url) -> list[str]:
    return [] if isinstance(url, str) and URL_RE.match(url) else [f"{where}: invalid URL {url!r}"]


def validate_schema(data: dict[str, list]) -> list[str]:
    errors: list[str] = []
    for name in ("talks", "resources", "excluded"):
        if not isinstance(data.get(name), list):
            errors.append(f"{name}.yaml: missing or not a YAML list")
    if errors:
        return errors

    for i, e in enumerate(data["talks"]):
        where = f"talks.yaml[{i}] {e.get('title', '?') if isinstance(e, dict) else ''!s}".rstrip()
        key_errors = _check_keys(where, e, TALK_KEYS, ordered=True)
        errors += key_errors
        if key_errors:
            continue
        if not isinstance(e["title"], str) or not e["title"].strip():
            errors.append(f"{where}: title must be a non-empty string")
        if not (_is_str_list(e["speakers"]) or e["speakers"] == []):
            errors.append(f"{where}: speakers must be a list of strings")
        if e["event"] is not None and not (isinstance(e["event"], str) and e["event"].strip()):
            errors.append(f"{where}: event must be a string or null")
        for key in ("year", "duration_seconds"):
            v = e[key]
            if v is not None and (not isinstance(v, int) or isinstance(v, bool) or v <= 0):
                errors.append(f"{where}: {key} must be a positive integer or null")
        if e["category"] not in CATEGORIES:
            errors.append(f"{where}: category {e['category']!r} is not in the allowed list")
        errors += _check_tags(where, e["tags"], e["category"] if isinstance(e["category"], str) else None)
        errors += _check_url(where, e["url"])
        if not isinstance(e["alternative_urls"], list):
            errors.append(f"{where}: alternative_urls must be a list")
        else:
            for u in e["alternative_urls"]:
                errors += _check_url(where, u)

    for i, e in enumerate(data["resources"]):
        where = f"resources.yaml[{i}] {e.get('title', '?') if isinstance(e, dict) else ''!s}".rstrip()
        key_errors = _check_keys(where, e, RESOURCE_KEYS, ordered=True)
        errors += key_errors
        if key_errors:
            continue
        if not isinstance(e["title"], str) or not e["title"].strip():
            errors.append(f"{where}: title must be a non-empty string")
        if e["type"] not in RESOURCE_TYPES:
            errors.append(f"{where}: type {e['type']!r} is not one of {RESOURCE_TYPES}")
        if not (_is_str_list(e["authors"]) or e["authors"] == []):
            errors.append(f"{where}: authors must be a list of strings")
        errors += _check_tags(where, e["tags"])
        errors += _check_url(where, e["url"])

    for i, e in enumerate(data["excluded"]):
        where = f"excluded.yaml[{i}] {e.get('url', '?') if isinstance(e, dict) else ''!s}".rstrip()
        key_errors = _check_keys(where, e, EXCLUDED_KEYS, ordered=True)
        errors += key_errors
        if key_errors:
            continue
        errors += _check_url(where, e["url"])
        if not isinstance(e["reason"], str) or not e["reason"].strip():
            errors.append(f"{where}: reason must be a non-empty string")
        if e["replaced_by"] is not None:
            errors += _check_url(where, e["replaced_by"])
    return errors


def _talk_urls(t: dict) -> list[str]:
    return [t["url"], *t["alternative_urls"]]


def validate_consistency(data: dict[str, list]) -> list[str]:
    """Uniqueness, sort order and replacement targets. Assumes the schema is valid."""
    errors: list[str] = []
    owner: dict[str, str] = {}
    for t in data["talks"]:
        for u in _talk_urls(t):
            if u in owner:
                errors.append(f"duplicate URL {u}: in {owner[u]!r} and talk {t['title']!r}")
            owner.setdefault(u, f"talk {t['title']}")
    for r in data["resources"]:
        if r["url"] in owner:
            errors.append(f"duplicate URL {r['url']}: in {owner[r['url']]!r} and resource {r['title']!r}")
        owner.setdefault(r["url"], f"resource {r['title']}")

    seen_excluded: set[str] = set()
    for x in data["excluded"]:
        if x["url"] in seen_excluded:
            errors.append(f"duplicate excluded URL {x['url']}")
        seen_excluded.add(x["url"])
        if x["url"] in owner:
            errors.append(f"excluded URL {x['url']} is also used by {owner[x['url']]!r}")
        if x["replaced_by"] is not None and x["replaced_by"] not in owner:
            errors.append(f"excluded URL {x['url']}: replaced_by {x['replaced_by']} is not in talks.yaml or resources.yaml")

    def check_sorted(name, entries, key):
        keys = [key(e) for e in entries]
        if keys != sorted(keys):
            first = next(i for i in range(len(keys) - 1) if keys[i] > keys[i + 1])
            errors.append(f"{name}: not sorted (entry {first + 1} {keys[first + 1]!r} should come earlier)")

    check_sorted("talks.yaml", data["talks"], lambda e: (e["category"], e["title"].casefold()))
    check_sorted("resources.yaml", data["resources"], lambda e: (e["type"], e["title"].casefold()))
    check_sorted("excluded.yaml", data["excluded"], lambda e: e["url"])
    return errors


def reconcile(data: dict[str, list], bookmarks: list[dict]) -> tuple[list[dict], list[str]]:
    """Map every original bookmark to exactly one outcome in data/.

    Entries that never came from a bookmark (new contributions) are fine.
    Returns (rows, errors). Each row: index, url, outcome, entry, note.
    """
    errors: list[str] = []
    places: dict[str, list[tuple[str, str]]] = {}
    talks_by_url: dict[str, dict] = {}
    for t in data["talks"]:
        places.setdefault(t["url"], []).append(("talk", t["title"]))
        talks_by_url[t["url"]] = t
        for u in t["alternative_urls"]:
            places.setdefault(u, []).append(("talk-alternative", t["title"]))
            talks_by_url[u] = t
    for r in data["resources"]:
        places.setdefault(r["url"], []).append(("resource", r["title"]))
    excluded = {x["url"]: x for x in data["excluded"]}
    for u in excluded:
        places.setdefault(u, []).append(("excluded", u))

    rows, first_index = [], {}
    for b in bookmarks:
        url, idx = b["url"], b["index"]
        found = places.get(url, [])
        if len(found) != 1:
            where = ", ".join(f"{k} {n!r}" for k, n in found) or "nowhere"
            errors.append(f"bookmark #{idx} {url}: must appear exactly once in data/, found {where}")
            rows.append({"index": idx, "url": url, "outcome": "unaccounted", "entry": None, "note": None})
            continue
        kind, name = found[0]
        if url in first_index:
            rows.append(
                {"index": idx, "url": url, "outcome": "duplicate", "entry": name, "note": f"same URL as #{first_index[url]}"}
            )
            continue
        first_index[url] = idx
        note = None
        if kind == "excluded":
            x = excluded[url]
            if x["replaced_by"]:
                target = places.get(x["replaced_by"], [("?", "?")])[0]
                kind, name, note = target[0], target[1], f"moved to {x['replaced_by']}"
            else:
                name, note = None, x["reason"]
        rows.append({"index": idx, "url": url, "outcome": kind, "entry": name, "note": note})
    return rows, errors


def validate(data: dict[str, list]) -> list[str]:
    """Schema, then consistency (duplicates, exclusions, sort order). Offline; data only."""
    errors = validate_schema(data)
    return errors or validate_consistency(data)


def main(argv: list[str], data_dir: Path = DATA) -> int:
    try:
        data = load_data(data_dir)
    except DataError as e:
        print("ERROR:", e)
        print("1 errors")
        return 1
    errors = validate(data)
    if not errors:
        print(f"talks={len(data['talks'])} resources={len(data['resources'])} excluded={len(data['excluded'])}")
    if "--reconcile-bookmarks" in argv and not errors:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from ingest_bookmarks import load_bookmarks  # archive tooling; needs beautifulsoup4 (dev group)

        bookmarks = load_bookmarks()
        rows, coverage_errors = reconcile(data, bookmarks)
        errors += coverage_errors
        counts: dict[str, int] = {}
        for r in rows:
            counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
        print("outcomes:", dict(sorted(counts.items())))
        print(f"{sum(r['outcome'] != 'unaccounted' for r in rows)}/{len(bookmarks)} bookmarks accounted for")
    for e in errors:
        print("ERROR:", e)
    print(f"{len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
