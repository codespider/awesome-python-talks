# Proposal

## Why

Phase 1 produced a validated dataset (`data/*.yaml`), but the public face of the repository is still a one-line README sitting next to a raw 2017 bookmark export that contains personal data. To become a community-friendly collection, the repository needs four things:
- a README generated from the dataset
- clear contribution and licensing terms
- the historical artefacts sanitised and archived
- validation that runs entirely offline, so it can be reused in CI later

## What Changes

- **Curation decisions (data only):**
  - Exclude three more resources: the "Evolution of DevOps" article, the Reddit question, and the Medium article list. They join the two existing exclusions (the Beazley search page and the removed Henney video).
  - Keep the Python Cookbook redirect mapping.
  - Result: 37 talks and 9 supplementary resources. Those counts are acceptance criteria for this migration only and are never hardcoded in tests.
- **Historical artefacts:**
  - Sanitise `book_marks.html` and `extracted_links.html`. Remove the `list=LL…` playlist ID, the `imm_mid`/`cmp` tracking parameters, `ADD_DATE` timestamps and `ICON` favicon data. Keep titles and destination URLs.
  - Move both files and `parse_video_links.ipynb` to `archive/2017/` with `git mv`, so git still records them as renames.
  - Add `archive/2017/README.md`. The notebook's code is not changed: its relative paths still work from `archive/2017/`.
- **Offline-first validation:**
  - `validate_data.py` checks schema and consistency by default, without reading historical files.
  - Bookmark reconciliation moves behind an explicit `--reconcile-bookmarks` flag that reads `archive/2017/book_marks.html`.
  - `check_links.py` checks only `data/` URLs, and only when run explicitly.
  - Unit tests mock all network calls.
- **README generator:** add `scripts/build_readme.py`, run as `uv run python scripts/build_readme.py`.
  - Input is `data/talks.yaml` and `data/resources.yaml` only. No network, no templating library, output is deterministic.
  - `--check` exits non-zero when `README.md` is out of date.
  - It renders statistics, a contents list, a table for each non-empty category, additional resources, related collections, origins, contributing and licence sections.
- **Docs and licensing:**
  - `CONTRIBUTING.md`.
  - `LICENSE` (MIT) for scripts and tests, and `LICENSE-CC-BY-4.0` for the curated dataset and documentation, both with standard unmodified texts.
  - The README explains which licence covers what, and states that third-party content is not covered by either.
- **Tooling:** add a minimal `pyproject.toml` (non-package, uv dependency groups) and `uv.lock`. This is needed because `uv run python <script>` ignores per-script inline dependencies. Phase 1 scripts are moved onto it.
- **Privacy scrub of committed text:** the real playlist ID also appears in Phase 1 test literals and OpenSpec documents. Replace it with a placeholder there. Git history is not rewritten.
- Out of scope: new talks, CI/CD configuration, GitHub settings, commits and pushes.

## Capabilities

### New Capabilities
- `readme-generation`: Builds the README from the curated dataset deterministically and offline (structure, talk tables, statistics, anchors, escaping), including a `--check` mode for outdated READMEs.
- `historical-archive`: Covers the sanitised, preserved 2017 artefacts: where they live, what was removed, notebook usability, and the guarantee that nothing else depends on them.
- `contribution-guidelines`: What qualifies for inclusion and how to add, correct or report a talk, using the same commands for validation and README regeneration.
- `project-licensing`: Dual licence scope (MIT for code, CC BY 4.0 for curation and documentation) and the boundary with third-party content.

### Modified Capabilities
- `curated-dataset`:
  - Exclusions become curator decisions that are not limited to the original bookmarks.
  - Bookmark coverage and traceability become an explicit reconciliation step instead of a default validation rule.
  - Default validation must not depend on historical files.
- `bookmark-ingestion`: The source export moves to `archive/2017/` in sanitised form. Personal-data handling changes from "flag" to "removed in the archived copy". Accounting runs only on reconciliation.
- `link-validation`: External checks are explicit and opt-in. Their input is the curated dataset only. Unit tests mock all network calls.

## Impact

- **New files:**
  - `scripts/build_readme.py`, `tests/test_build_readme.py`
  - `CONTRIBUTING.md`, `LICENSE`, `LICENSE-CC-BY-4.0`
  - `archive/2017/README.md`
  - `pyproject.toml`, `uv.lock`
- **Rewritten:** `README.md`, now generated.
- **Moved and sanitised:** `book_marks.html`, `extracted_links.html` and `parse_video_links.ipynb` move to `archive/2017/`.
- **Modified:**
  - `data/excluded.yaml`, `data/resources.yaml`
  - `scripts/ingest_bookmarks.py`, `scripts/validate_data.py`, `scripts/check_links.py`, `scripts/phase1_report.py` (paths, flags, removal of inline dependency headers)
  - `tests/*` (placeholder playlist ID, mocked network, reconciliation behind the archive)
  - Phase 1 OpenSpec text (placeholder playlist ID)
- **Dependencies:**
  - Runtime: `pyyaml`
  - `dev` group: `pytest`, `beautifulsoup4`
  - `linkcheck` group: `yt-dlp`
- **Copyright line:** the MIT copyright holder is taken from the repository's git author name, `Karthikkannan Maruthamuthu`, with the years 2017–2026.
- **Known limitation:** the unsanitised originals stay in git history because history is not rewritten. Anyone can still see the playlist ID by browsing old commits.
