# Tasks

## 1. Tooling baseline

- [x] 1.1 Add `pyproject.toml` (D1: non-package; `pyyaml` runtime; `dev` and `linkcheck` groups), remove the PEP 723 headers from `scripts/*.py`, and generate `uv.lock`. Verify: `uv run pytest` passes (63 existing tests), and `uv run python scripts/validate_data.py` runs without `ModuleNotFoundError`.
- [x] 1.2 Add a `tests/conftest.py` fixture that blocks real socket connections for the whole test session. Verify: the full suite still passes, and a throwaway test calling `urllib.request.urlopen` fails with the blocking error (delete the throwaway test afterwards).

## 2. Privacy scrub and archive

- [x] 2.1 Replace the real playlist ID with `LLexampleLikedVideos000000` (D9) in:
  - `tests/test_ingest.py`
  - the three archived Phase 1 OpenSpec files
  - `openspec/specs/bookmark-ingestion/spec.md`

  Verify: a fixed-string search for the original playlist ID (kept outside the repository) finds nothing in `openspec/`, `tests/` or anywhere else except the two HTML files sanitised in 2.2.
- [x] 2.2 Sanitise `book_marks.html` and `extracted_links.html` (D6). Verify: there are no matches for `list=`, `index=`, `&t=`, `ADD_DATE`, `ICON=`, `imm_mid` or `cmp=` in either file. Also, compared with `git show HEAD:<file>`, both files still have 56 anchors with the same titles, and every href canonicalises to the same URL as before.
- [x] 2.3 `git mv` the two HTML files and the notebook to `archive/2017/`, and update the path constants in `ingest_bookmarks.py` and `phase1_report.py` (D10). Verify: `git status` shows three renames, and `uv run python scripts/ingest_bookmarks.py` reports 56 records and 0 mismatches.
- [x] 2.4 Check the notebook against D7. Verify: the code cells in the moved notebook are identical to the ones in `git show HEAD:parse_video_links.ipynb`, and executing the notebook in a temporary copy of `archive/2017/` produces 56 anchors with the same URLs and titles as the archived `extracted_links.html`.
- [x] 2.5 Write `archive/2017/README.md`, covering:
  - what the files are
  - what was sanitised, including that the originals remain in git history
  - the notebook run command
  - that nothing else depends on these files

  Verify: the notebook command in it runs as written from a temporary copy.
- [x] 2.6 Add `tests/test_archive.py`, which skips when `archive/` is absent. It asserts the sanitisation invariants and 56 anchors. Verify: it passes, and it reports skipped when `archive/` is moved aside.

## 3. Validation split and link checker

- [x] 3.1 Make `validate_data.py` check only schema and consistency by default, reading `data/` only. Move bookmark coverage behind `--reconcile-bookmarks` and drop the requirement that every entry traces back to a bookmark (D2). Add the rule that an excluded URL cannot also be published, if it isn't already enforced. Update `tests/test_validate.py`:
  - default mode passes with an untraceable new talk
  - reconciliation fails on a missing bookmark
  - an excluded URL that is also published is rejected

  Verify: `uv run pytest` passes; `uv run python scripts/validate_data.py` passes with `archive/` moved aside; `--reconcile-bookmarks` reports `56/56`.
- [x] 3.2 Make `check_links.collect_urls()` read only `data/` and import `yt_dlp` lazily (D3). Add mocked tests in `tests/test_check_links.py` for:
  - 404 twice → removed
  - 403 → restricted
  - 429 → temporarily_unavailable
  - redirect → redirected with `final_url`
  - yt-dlp "Private video" → private
  - yt-dlp bot check followed by oEmbed 200 → available
  - default inputs equal the set of URLs in `data/`

  Verify: `uv run pytest` passes with the socket blocker active.

## 4. Curation decisions

- [x] 4.1 Apply D5 to the data:
  - add the Medium, Reddit and DevOps exclusions, folding the DevOps redirect note into its reason
  - remove those three entries from `resources.yaml`
  - give the GitHub resources `owner/repo` titles
  - keep the sort order

  Verify: `uv run python scripts/validate_data.py` reports 0 errors; `--reconcile-bookmarks` reports `56/56`; a one-off count shows 37 talks and 9 resources. That count is an acceptance check for this migration only and is not added to tests.

## 5. README generator

- [x] 5.1 Implement `scripts/build_readme.py` (D4): validation gate, statistics, contents with anchors, category tables, alternative links, Additional Resources (Books and Articles, Other Resources), Related Collections with a non-affiliation note, Origins (the exact paragraph you supplied, with a notebook link), Contributing, License, and `--check`. Verify: `uv run python scripts/build_readme.py` writes `README.md`, and running it a second time leaves `git diff --stat README.md` unchanged from the first run.
- [x] 5.2 Add `tests/test_build_readme.py`, using small fixtures with no hardcoded collection counts. It must cover:
  - determinism (two renders are identical)
  - category grouping and taxonomy order
  - empty categories omitted
  - duration formatting (`25:38`, `05:30`, `3:01:53`, `—`)
  - unknown metadata shown as `—`
  - multiple speakers
  - Markdown escaping (`|`, `[]`, `_`, `*`, parentheses in a URL)
  - duplicate URL blocks generation
  - statistics computed from the fixture (counts, year range, no year range when no years are known)
  - `--check` returns 0 when current and non-zero when stale, and doesn't write either way
  - excluded URLs never rendered
  - anchors for every allowed category match the GitHub algorithm and resolve to rendered headings
  - pyvideo alternatives hidden and the YouTube alternative shown
  - a real-data test asserting the committed README is current

  Verify: `uv run pytest` passes.

## 6. Documentation and licences

- [x] 6.1 Add `LICENSE` (the SPDX MIT text, with the copyright line from D8) and `LICENSE-CC-BY-4.0` (fetched verbatim from creativecommons.org `legalcode.txt`). Verify: `LICENSE` differs from the SPDX template only in the copyright line, and `LICENSE-CC-BY-4.0` is byte-identical to a fresh download of `legalcode.txt`.
- [x] 6.2 Write `CONTRIBUTING.md` covering:
  - inclusion criteria, with a preference for original and official recordings
  - how to add or correct a talk
  - the schema, with a full example
  - the allowed categories
  - the offline commands, and the separate link-check command
  - how to report a broken link
  - the policy on spam and duplicates

  Verify: every command in it runs as written from the repo root, and the YAML example passes `validate_schema` when pasted into a fixture test.
- [x] 6.3 Regenerate `README.md` so it includes the final License and Contributing sections. Verify: `uv run python scripts/build_readme.py --check` exits 0.

## 7. Final validation

- [x] 7.1 Run the full offline suite:
  - `uv run pytest`
  - `uv run ruff check scripts tests`
  - `uv run python scripts/validate_data.py`
  - `uv run python scripts/validate_data.py --reconcile-bookmarks`
  - `uv run python scripts/build_readme.py --check`

  Verify: all pass. Also run the README build twice and confirm `README.md` is byte-identical between the two runs.
- [x] 7.2 Check offline independence. Verify: with networking blocked through the test socket guard, and with `archive/` and `reports/` moved aside, README generation, `--check` and default validation all succeed. Restore both directories afterwards.
- [x] 7.3 Check privacy and links. Verify:
  - `git grep` over the working tree finds no original playlist ID, `ADD_DATE` or `ICON="data:`
  - `README.md` contains none of the URLs in `excluded.yaml`, and no URL that the most recent link check classified as `removed`/`private`
  - an explicit `uv run --group linkcheck python scripts/check_links.py` reports no removed or private URL in `data/`, or any finding is reported
- [x] 7.4 Check repository hygiene. Verify:
  - `git status` lists no `reports/` paths
  - git sees three renames under `archive/2017/`
  - nothing has been staged, committed or pushed
  - `openspec validate phase2-publish-collection --strict` passes
- [x] 7.5 Present to the user:
  - a summary of the changes
  - the final repository tree
  - a README preview
  - the collection statistics
  - test and validation results
  - unresolved concerns (including the playlist ID that remains in git history)
  - a suggested commit message

  Then stop for review.

## Workflow follow-up

- Commit only after the user approves the review. Do not push without explicit instruction.
- Archive this change once Phase 2 is accepted.
- Future phase: scheduled network link checking in CI, reusing `uv run --group linkcheck python scripts/check_links.py`.
