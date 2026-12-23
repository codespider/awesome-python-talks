# Tasks

## 1. Preflight

- [x] 1.1 Re-check `git status`: the tree should be clean apart from `openspec/`. Verify: `git diff --exit-code -- book_marks.html extracted_links.html parse_video_links.ipynb README.md` exits 0. The same command is the final no-change check in 6.3.
- [x] 1.2 Add `.gitignore` containing `/reports/`, and create `data/`, `scripts/`, `tests/` and `reports/phase1/`. Verify: `git check-ignore reports/phase1/x` prints a match, and `git status` lists `.gitignore` but not `reports/`.

## 2. Ingestion and canonicalisation

- [x] 2.1 Write `scripts/ingest_bookmarks.py` (PEP 723, `beautifulsoup4`) with `load_bookmarks()`. It returns all anchors from `book_marks.html` with index, raw URL and raw title, and cross-checks them against `extracted_links.html`. Verify: `uv run scripts/ingest_bookmarks.py` reports 56 records and 0 mismatches.
- [x] 2.2 Add title cleaning (entities, `(N)` prefixes, platform affixes, whitespace), and add `tests/conftest.py` plus `tests/test_ingest.py` covering the spec examples (#2, #15). Verify: the pytest run passes, and the 56 cleaned titles in the inventory look right on review.
- [x] 2.3 Add URL canonicalisation (D3) and the exact-duplicate grouping, with tests. The tests check that #3 loses `list=LL…`, that #15 and #29 share a key, that #6 and #7 share a key, that #30 loses `imm_mid`/`cmp`, and that #0 keeps `search_query`. Verify: the pytest run passes.
- [x] 2.4 Have the script write `reports/phase1/inventory.json`, which is output only. Verify: the file has 56 records with raw and cleaned fields, canonical URL and group key, and `git status` does not list it.

## 3. Link validation

- [x] 3.1 Write `scripts/check_links.py` (PEP 723, `yt-dlp`) implementing the D4 rules per platform, with per-host rate limiting and retry. URLs come from `load_bookmarks()` and from `data/*.yaml` if present, never from `reports/`. Put the response-to-status mapping in a pure function and cover it with `tests/test_check_links.py`, using fixed inputs: 403 → restricted, 429 → temporarily_unavailable, "Private video" → private, 404 twice → removed. Verify: the pytest run passes, and a dry run on 3 sample URLs (YouTube, Vimeo, pyvideo) gives sensible statuses.
- [x] 3.2 Check every unique canonical bookmark URL, including redirect targets, and write `reports/phase1/link-check.json`. Verify: every URL has exactly one allowed status, and no 403/429/challenge response is classified `removed`.
- [x] 3.3 For each talk URL marked `removed`/`private`, and each old pyvideo path that returns 404, search pyvideo.org, archive.org, the official conference channels and speaker pages for the same recording. Accept a candidate only when speaker, title and event match. Record each accepted replacement in `data/excluded.yaml` (`url`, `reason`, `replaced_by`). Verify: `check_links.py` reports the accepted URLs as `available`, and every rejected candidate is listed in the apply summary with a one-line reason.

## 4. Enrichment and curation

- [x] 4.1 Confirm or adjust the triage in design.md for all 56 indices (talk / talk-alternative / duplicate / resource / excluded), including cross-platform merges. Verify: the counts sum to 56.
- [x] 4.2 For each talk, gather title, speakers, event, event year and duration using the D5 sources, keeping conference year separate from upload year. Verify: every non-null speaker, event and year can be traced to the talk's linked pages, or to a source cited in the apply summary. Unknown values are left `null`.
- [x] 4.3 Assign a category (D6) and tags (lowercase kebab-case) to each talk, and a type and tags to each resource. Verify: only allowed categories are used, and each used category has at least one talk.
- [x] 4.4 Write `data/talks.yaml`, `data/resources.yaml` and `data/excluded.yaml` (which includes #0 and any replaced URLs) following the `curated-dataset` schemas and sort orders. Verify: all three files parse, and the counts match 4.1.

## 5. Dataset validation

- [x] 5.1 Write `scripts/validate_data.py` (PEP 723, `pyyaml`, `beautifulsoup4`). It reads only `book_marks.html` and `data/`, reusing `load_bookmarks()`. It checks:
  - exact keys and types for all three schemas
  - allowed categories and resource types
  - tag format
  - absolute URLs
  - URL uniqueness
  - sort order
  - that `replaced_by` targets exist
  - that no transient fields are present

  Add `tests/test_validate.py` with small fixture datasets that trigger each failure: a duplicate URL, a bad category, a dangling `replaced_by`, a missing key. Verify: the pytest run passes, and `uv run scripts/validate_data.py` reports 0 errors on the real data.
- [x] 5.2 Add the coverage check to `validate_data.py`. Every bookmark's canonical URL must appear exactly once across talks (`url`/`alternative_urls`), resources and exclusions, and every dataset entry must trace back to a bookmark, directly or through `replaced_by`. Add a test for a missing bookmark. Verify: the script prints `56/56 bookmarks accounted for`, and the result is the same after `mv reports /tmp/reports-bak` (restore it afterwards).

## 6. Report and final checks

- [x] 6.1 Write `scripts/phase1_report.py` (D7), which regenerates `reports/phase1/phase1-report.md` from the originals and `data/`, with a fresh link check or `--offline`. The report must contain:
  - the totals: original entries, unique URLs, unique talks, duplicates, non-video resources
  - verified, broken and unverified link counts
  - missing metadata
  - replacements found
  - the manual-review list (#0, #1, #30, #38, plus any others)
  - category distribution
  - privacy flags (`list=LL…` in both HTML files, `ADD_DATE`)
  - the `jhermann/awesome-python-talks` name-collision note
  - the recommended Phase 2 structure
  - the full 56-row accounting table

  Verify: deleting `reports/phase1/phase1-report.md` and rerunning the script recreates it, and its totals match `validate_data.py`.
- [x] 6.2 Check that nothing committed depends on reports. Verify: `rg -n 'reports/' scripts tests` shows only write or output paths, never inputs; and with `reports/` moved aside, `pytest tests/` and `validate_data.py` both pass. Restore `reports/` afterwards. Generated reports are kept, not deleted.
- [x] 6.3 Run the final integrity check. Verify: the `git diff --exit-code` from 1.1 still exits 0. `git status` lists only `.gitignore`, `data/`, `scripts/`, `tests/` and `openspec/` as new, with `reports/` ignored. Nothing has been committed or pushed.
- [x] 6.4 Present a summary of all changes to the user and stop for review.

## Workflow follow-up

- When the user asks, commit `.gitignore`, `data/`, `scripts/`, `tests/` and `openspec/`. Never commit `reports/`.
- Archive this change once Phase 1 is accepted.
