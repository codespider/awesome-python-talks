"""Regenerate the Phase 1 report from the original files and data/.

Never reads reports/; always rebuilds it. Runs a fresh link check unless --offline.

    uv run python scripts/phase1_report.py            # with live link check (slow, network)
    uv run python scripts/phase1_report.py --offline  # link statuses shown as unverified
"""

from __future__ import annotations

import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_links import collect_urls, run_checks, write_results  # noqa: E402
from ingest_bookmarks import BOOKMARKS, EXTRACTED, ROOT, cross_check, load_bookmarks  # noqa: E402
from validate_data import CATEGORIES, load_data, reconcile, validate  # noqa: E402

REPORT = ROOT / "reports" / "phase1" / "phase1-report.md"

WORKING = {"available"}
BROKEN = {"removed", "private"}

# Editorial notes that are commentary, not curation decisions (those live in data/).
REVIEW_NOTES = {
    "https://www.oreilly.com/radar/the-evolution-of-devops/": "General DevOps article; weak Python relevance. Keep or drop?",
    "https://www.reddit.com/r/learnpython/comments/5xo8zr/i_have_a_function_that_parses_a_large_block_of/": "Single Q&A thread; low lasting value. Keep or drop?",
    "https://github.com/jhermann/awesome-python-talks": "Existing project with the same name as this repository. Decide naming/attribution in Phase 2.",
}

PHASE2 = """\
```
awesome-python-talks/
├── README.md               # generated from data/ (Phase 2), plus a short hand-written intro
├── CONTRIBUTING.md         # how to propose a talk; schema and inclusion criteria
├── LICENSE                 # e.g. CC0-1.0 or CC-BY-4.0 for the list content
├── data/
│   ├── talks.yaml
│   ├── resources.yaml
│   └── excluded.yaml
├── scripts/
│   ├── ingest_bookmarks.py # keep only while the legacy export exists
│   ├── check_links.py
│   ├── validate_data.py
│   └── build_readme.py     # new: renders README.md from data/
├── tests/
├── archive/2017/           # moved: book_marks.html (sanitised), extracted_links.html, parse_video_links.ipynb
└── .gitignore              # /reports/
```
Suggested Phase 2 steps:
- Sanitise or remove the personal data flagged above before wider publication.
- Move the 2017 artefacts into `archive/` (or drop them, since git history keeps them).
- Add `build_readme.py` and a README freshness check to `validate_data.py`.
- Optionally add a lightweight CI workflow running `pytest` and `validate_data.py`, but not network link checks."""


def md(text) -> str:
    return "" if text is None else str(text).replace("|", "\\|").replace("\n", " ")


def privacy_flags() -> list[str]:
    flags = []
    for path in (BOOKMARKS, EXTRACTED):
        text = path.read_text(encoding="utf-8")
        for m in sorted(set(re.findall(r"list=(LL[\w-]+)", text))):
            flags.append(
                f'`{path.name}`: YouTube "Liked videos" playlist `list={m}`. It identifies the owner\'s YouTube channel. **Remove before publication.**'
            )
        dates = re.findall(r'ADD_DATE="(\d+)"', text)
        if dates:
            when = sorted({time.strftime("%Y-%m-%d", time.gmtime(int(d))) for d in dates})
            flags.append(
                f"`{path.name}`: {len(dates)} `ADD_DATE` bookmark timestamps ({', '.join(when)}). These reveal when the owner saved the links; low sensitivity, but strip them if the file is republished."
            )
        icons = len(re.findall(r'ICON="data:', text))
        if icons:
            flags.append(
                f"`{path.name}`: {icons} embedded favicon data URIs. Not personal, but bulky; drop them if the file is sanitised."
            )
    return flags


def build(offline: bool) -> str:
    bookmarks = load_bookmarks()
    mismatches = cross_check(bookmarks)
    data = load_data()
    errors = validate(data)
    rows, coverage_errors = ([], []) if errors else reconcile(data, bookmarks)
    errors += coverage_errors
    talks, resources, excluded = data["talks"], data["resources"], data["excluded"]

    if offline:
        results, checked_at = (
            {u: {"status": "unverified", "evidence": "offline run"} for u in collect_urls()},
            "not checked (--offline)",
        )
    else:
        results = run_checks(collect_urls())
        checked_at = write_results(results)

    by_index = {b["index"]: b for b in bookmarks}
    canonical = {b["url"] for b in bookmarks}
    status_counts = Counter(r["status"] for r in results.values())
    outcome_counts = Counter(r["outcome"] for r in rows)

    # Per-entry bookmark counts (extra bookmarks for the same item are duplicates).
    entry_hits = Counter(r["entry"] for r in rows if r["entry"])
    duplicate_entries = sum(n - 1 for n in entry_hits.values() if n > 1)

    current_urls = [t["url"] for t in talks] + [u for t in talks for u in t["alternative_urls"]] + [r["url"] for r in resources]
    working = [
        u
        for u in current_urls
        if results.get(u, {}).get("status") in WORKING
        or (results.get(u, {}).get("status") == "redirected" and results[u].get("final_status") == "available")
    ]
    broken = {u: r for u, r in results.items() if r["status"] in BROKEN}
    shaky = {u: r for u, r in results.items() if r["status"] in {"unverified", "restricted", "temporarily_unavailable"}}

    out = []
    w = out.append
    w("# Phase 1 report: awesome-python-talks\n")
    w(f"Generated by `scripts/phase1_report.py` on {time.strftime('%Y-%m-%d', time.gmtime())}. Link check: {checked_at}.")
    w("This file is transient (git-ignored) and can be regenerated. The curated decisions live in `data/`.\n")

    w("## Totals\n")
    w("| Measure | Count |\n|---|---|")
    for label, value in [
        ("Original bookmark entries (`book_marks.html`)", len(bookmarks)),
        ("Mismatches vs `extracted_links.html`", len(mismatches)),
        ("Unique raw URLs", len({b["raw_url"] for b in bookmarks})),
        ("Unique canonical URLs", len(canonical)),
        ("Unique talks (`talks.yaml`)", len(talks)),
        ("Duplicate bookmark entries (same URL, or same talk on another platform)", duplicate_entries),
        ("Non-video resources (`resources.yaml`)", len(resources)),
        ("Excluded bookmarks (no replacement)", sum(1 for x in excluded if not x["replaced_by"])),
        ("Moved URLs recorded with `replaced_by`", sum(1 for x in excluded if x["replaced_by"])),
        ("Dataset validation errors", len(errors)),
        ("Bookmarks accounted for", f"{sum(r['outcome'] != 'unaccounted' for r in rows)}/{len(bookmarks)}"),
    ]:
        w(f"| {label} | {value} |")
    w("\nOutcomes per bookmark: " + ", ".join(f"{k} {v}" for k, v in sorted(outcome_counts.items())) + ".\n")

    w("## Link validation\n")
    w(f"Checked {len(results)} URLs: every canonical bookmark URL plus every URL in `data/`.\n")
    w("| Status | Count |\n|---|---|")
    for s in ("available", "redirected", "removed", "private", "restricted", "temporarily_unavailable", "unverified"):
        w(f"| {s} | {status_counts.get(s, 0)} |")
    w(f"\n- **Verified working dataset links:** {len(working)} of {len(current_urls)}")
    w(f"- **Broken or unavailable:** {len(broken)}")
    for u, r in broken.items():
        w(f"  - {u}: {r['status']} ({md(r['evidence'])})")
    w(f"- **Unverified, restricted or temporarily unavailable:** {len(shaky)}")
    for u, r in shaky.items():
        w(f"  - {u}: {r['status']} ({md(r['evidence'])})")
    redirected = {u: r for u, r in results.items() if r["status"] == "redirected"}
    if redirected:
        w(f"- **Redirected:** {len(redirected)}")
        for u, r in redirected.items():
            w(f"  - {u} → {r.get('final_url')} (target: {r.get('final_status')})")
    w("")

    w("## Replacement URLs discovered\n")
    for x in excluded:
        if x["replaced_by"]:
            w(f"- {x['url']} → {x['replaced_by']}: {md(x['reason'])}")
    promoted = [t for t in talks if t["url"] not in canonical]
    for t in promoted:
        w(
            f"- *{md(t['title'])}*: primary set to the official recording {t['url']}. The bookmarked URL is kept as an alternative."
        )
    w("\nNo removed talk was replaced; see the manual-review list.\n")

    w("## Missing metadata\n")
    missing = []
    for t in talks:
        gaps = [k for k in ("event", "year", "duration_seconds") if t[k] is None] + (["speakers"] if not t["speakers"] else [])
        if gaps:
            lead = ""
            meta = results.get(t["url"], {}).get("metadata") or {}
            if "year" in gaps and meta.get("upload_date"):
                lead = f" (upload date {meta['upload_date']} is a lead, not the event year)"
            missing.append(f"- *{md(t['title'])}*: {', '.join(gaps)}{lead}")
    w("\n".join(missing) if missing else "None.")
    w("")

    w("## Manual review\n")
    for x in excluded:
        if not x["replaced_by"]:
            idx = [b["index"] for b in bookmarks if b["url"] == x["url"]]
            w(f"- #{', #'.join(map(str, idx))} {x['url']}: {md(x['reason'])}")
    for u, note in REVIEW_NOTES.items():
        w(f"- {u}: {note}")
    for u, r in shaky.items():
        w(f"- {u}: link {r['status']}; check manually in a browser.")
    for t in talks:
        if not t["speakers"] or t["year"] is None:
            w(f"- *{md(t['title'])}*: incomplete metadata (see above).")
    archive_primary = [t for t in talks if "archive.org" in t["url"]]
    for t in archive_primary:
        w(
            f"- *{md(t['title'])}*: primary is the archive.org mirror of the official recording, per the URL-preference rule. Consider whether a YouTube copy is friendlier for readers."
        )
    keynotes_elsewhere = [t for t in talks if "keynote" in t["tags"] and t["category"] != "Keynotes"]
    for t in keynotes_elsewhere:
        w(f"- *{md(t['title'])}*: keynote classified by topic as **{t['category']}**. Confirm.")
    w("")

    w("## Category distribution\n")
    w("| Category | Talks |\n|---|---|")
    cat_counts = Counter(t["category"] for t in talks)
    for c in CATEGORIES:
        if cat_counts.get(c):
            w(f"| {c} | {cat_counts[c]} |")
    unused = [c for c in CATEGORIES if not cat_counts.get(c)]
    w(f"\nUnused (dropped for now): {', '.join(unused)}.\n")
    type_counts = Counter(r["type"] for r in resources)
    w("Resources by type: " + ", ".join(f"{k} {v}" for k, v in sorted(type_counts.items())) + ".\n")

    w("## Privacy flags in the original export\n")
    for f in privacy_flags():
        w(f"- {f}")
    w("- The original files were **not** modified in Phase 1.\n")

    w("## Recommended repository structure for Phase 2\n")
    w(PHASE2 + "\n")

    w("## Accounting of every original bookmark\n")
    w("| # | Original title (cleaned) | Outcome | Dataset entry | Note |\n|---|---|---|---|---|")
    for r in rows:
        b = by_index[r["index"]]
        w(f"| {r['index']} | {md(b['title'])} | {r['outcome']} | {md(r['entry'])} | {md(r['note'])} |")
    if errors:
        w("\n## Validation errors\n")
        for e in errors:
            w(f"- {md(e)}")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    text = build(offline="--offline" in argv)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")
    print(f"wrote {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
