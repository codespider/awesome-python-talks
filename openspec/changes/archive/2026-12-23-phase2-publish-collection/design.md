# Design

## Context

State after Phase 1, which is archived as `openspec/changes/archive/2026-12-23-phase1-curate-dataset`:
- `data/` holds 37 talks, 12 resources and 4 exclusions.
- There are four scripts with PEP 723 inline dependencies, and 63 offline tests.
- `reports/` is git-ignored.
- The 2017 artefacts sit at the repo root, still containing the personal data flagged in Phase 1.

Two constraints discovered while planning:
- **`uv run python scripts/x.py` does not honour PEP 723 metadata.** Without a project it runs with no third-party packages (`ModuleNotFoundError: yaml` was observed). The entry point you asked for therefore needs a project file.
- **The real Liked-videos playlist ID appears in seven places:** both HTML files, `tests/test_ingest.py`, the archived Phase 1 proposal, design and spec, and the main `bookmark-ingestion` spec.

Motivation: see proposal.md. Requirements: see `specs/`.

## Goals / Non-Goals

**Goals:**
- One set of offline commands that a future GitHub Actions job can run unchanged.
- Stdlib-only rendering. PyYAML stays the only runtime dependency.
- Minimal changes to Phase 1 scripts and to the 2017 notebook.

**Non-Goals:**
- A templating engine, static site, badges, or README sections beyond the requested structure plus `## License`.
- Scheduled link checking or CI configuration.
- Cleaning git history.

## Decisions

### D1. Minimal non-package `pyproject.toml` with dependency groups
The project file:
```toml
[project]
name = "awesome-python-talks"
version = "0"
requires-python = ">=3.10"
dependencies = ["pyyaml"]

[dependency-groups]
dev = ["pytest", "beautifulsoup4", "ruff"]   # uv installs the dev group by default
linkcheck = ["yt-dlp"]                        # opt-in only: uv run --group linkcheck ...

[tool.uv]
package = false
```
- `uv.lock` is committed so every run resolves the same versions. A clean environment can reproduce the build with `uv run --locked`.
- `beautifulsoup4` is imported lazily inside `ingest_bookmarks`, only where HTML is parsed. URL helpers, `validate_data` (default mode), `build_readme` and `check_links` therefore need only PyYAML (plus `yt-dlp` for real link checks). Offline tests never need the `linkcheck` group.
- The PEP 723 headers are removed from the scripts, so dependencies are declared in only one place.
- *Alternatives considered:* keeping PEP 723 and documenting `uv run scripts/build_readme.py` (rejected: it contradicts the entry point you specified); a dependency-free generator with a hand-written YAML parser (fragile).

**Commands.** These are documented in CONTRIBUTING.md and are the ones future CI will reuse:

| Purpose | Command | Network |
|---|---|---|
| Tests | `uv run pytest` | no |
| Lint | `uv run ruff check scripts tests` | no |
| Validate data | `uv run python scripts/validate_data.py` | no |
| Build README | `uv run python scripts/build_readme.py` | no |
| README up to date? | `uv run python scripts/build_readme.py --check` | no |
| Reconcile 2017 bookmarks | `uv run python scripts/validate_data.py --reconcile-bookmarks` | no |
| Check links (opt-in) | `uv run --group linkcheck python scripts/check_links.py` | **yes** |

### D2. Validation split: default checks vs reconciliation
- `validate_data.py` by default runs `validate_schema` plus `validate_consistency`, reading `data/` only.
- `--reconcile-bookmarks` additionally parses the archive through `ingest_bookmarks` (which lazily needs `beautifulsoup4`, in the dev group), loads `archive/2017/book_marks.html` and runs `account()`.
- The traceability check, which required every entry to trace back to a bookmark, is removed, so new contributions validate. The check that every bookmark is accounted for stays under reconciliation.
- `account()` already reports outcomes. The rule that excluded URLs must be bookmarks only applies during reconciliation.
- *Alternative considered:* a separate `reconcile.py` script. Rejected: it would duplicate the loading code, and the flag keeps the commands discoverable.

### D3. `check_links.py` becomes data-only and testable
- `collect_urls()` reads only `data/*.yaml`. Positional URLs still work, for one-off checks.
- `yt_dlp` is imported lazily inside `check_youtube`.
- The tests stub the network layer: they monkeypatch `check_links._get` and insert a fake `yt_dlp` module into `sys.modules`. They then exercise `check()`, `check_generic()` and `check_youtube()`, including the HTTP sequences 404→404, 403 and 429.
- A pytest `conftest` fixture blocks `socket.socket.connect` during tests, so an accidental real request fails loudly.

### D4. `build_readme.py`: one file, plain functions
The structure:
- `load()` uses `validate_data.load_data`, `validate_schema` and `validate_consistency`. Any error is printed and the script exits 1.
- `render(talks, resources) -> str` assembles the sections in order, using these helpers:

| Helper | Purpose |
|---|---|
| `fmt_duration(seconds)` | `MM:SS` under one hour, `H:MM:SS` otherwise, `—` when unknown |
| `esc(text)` | Backslash-escapes `\ \| * _ \` [ ] < >` |
| `link_target(url)` | Percent-encodes spaces and `( )` |
| `github_anchor(heading)` | Lowercase; drop characters outside `[a-z0-9 _-]`; spaces → `-` |
| `alt_links(talk)` | Only YouTube, Vimeo and archive.org alternatives on a different platform from the primary, labelled `YouTube`, `Vimeo` or `Internet Archive` |
| `stats(talks, resources)` | The statistics line |

- `main(argv)` either writes `README.md` or, with `--check`, compares and exits 1 with `README.md is out of date. Run: uv run python scripts/build_readme.py`.

Output rules:
- The first line is `<!-- Generated by scripts/build_readme.py from data/. Do not edit by hand. -->`. It is invisible on GitHub and stable between runs.
- Category order comes from `validate_data.CATEGORIES`. That list already matches the requested section order for the categories in use.
- Rows are sorted by `(year is None, -(year or 0), title.casefold())`.
- Resource groups: `book`, `article` and `documentation` go under Books and Articles. `repository` and `discussion` go under Other Resources. `curated-list` goes under Related Collections.

Example of the output:
```markdown
# Awesome Python Talks

A curated collection of Python talks, conference presentations and tutorials for software engineers.

37 talks in 9 categories, presented between 2007 and 2017, plus 9 additional resources.

## Contents

- [Python Fundamentals and Idioms](#python-fundamentals-and-idioms) (11)
...
- [Additional Resources](#additional-resources)

## Python Fundamentals and Idioms

| Talk | Speaker | Event | Year | Duration |
|---|---|---|---|---|
| [Prehistoric Patterns in Python](https://www.youtube.com/watch?v=V5-JH23Vk0I) | Lennart Regebro | PyCon US | 2017 | 29:18 |
```
- *Alternatives considered:* Jinja2 (you asked for no templating framework); bullet lists per talk (the table was specified, and five short columns read acceptably on mobile because GitHub tables scroll sideways).

### D5. Curation edits (data only)
- **`excluded.yaml`** gains three entries, all with `replaced_by: null`:
  - the Medium URL: "returned 410 Gone during the Phase 1 check; curator treats it as removed"
  - the Reddit URL: "single Q&A thread, not a lasting resource"
  - the DevOps bookmark URL: "general DevOps article, not Python-specific; moved to https://www.oreilly.com/radar/the-evolution-of-devops/"

  The DevOps entry *replaces* its current redirect mapping. An entry's `replaced_by` must point to a published URL, and the new address is no longer published. This is the "Moved resource later excluded" scenario. The Python Cookbook redirect stays as it is.
- **`resources.yaml`** drops those three entries, leaving 9.
- GitHub resources get `owner/repo` titles, for example `kennethreitz/setup.py: A Human's Ultimate Guide to setup.py`, so the README keeps the attribution without inventing author names.
- 37 talks and 9 resources are checked once in this change's tasks, and never in tests.

### D6. Sanitising the archive
A one-off, uncommitted transformation runs before the `git mv`:
- Delete the `ADD_DATE="…"` and `ICON="…"` attributes.
- In every `href`, drop these query parameters: `imm_mid` and `cmp` everywhere; `list`, `index` and `t` on YouTube watch URLs.
- Keep the scheme, host, path, the other parameters, and fragments.

Why `list` and `index` are removed even for the `PL…` playlist on #1: playlist IDs can be user-owned, ownership can't be verified, and removing them doesn't change the destination video. `t` is removed unless it marks the start of a specific talk within a longer recording. The export has two: #29 `t=200s` and #35 `t=296s`. Both videos contain a single talk, so these are personal playback positions and are removed. Titles stay verbatim, including the `(1)` notification counters, so the history stays faithful.

The step is checked by:
- a test that parses the archived files and asserts the sanitisation invariants
- a check that the canonical URLs and titles are unchanged compared with the pre-sanitisation `git show HEAD:book_marks.html`

### D7. Notebook untouched
The relative paths `book_marks.html` and `extracted_links.html` resolve correctly when the notebook runs from `archive/2017/`, so its JSON is moved byte-for-byte. To verify it, copy `archive/2017/` to a temporary directory and run `uv run --with nbconvert --with ipykernel --with beautifulsoup4 jupyter nbconvert --to notebook --execute` there, so the archived `extracted_links.html` is never overwritten. Then compare the anchors. `archive/2017/README.md` documents the command.

### D8. Licences
- `LICENSE`: the SPDX MIT text, `Copyright (c) 2017-2026 Karthikkannan Maruthamuthu`. The name is the repository's git author name.
- `LICENSE-CC-BY-4.0`: downloaded verbatim from `https://creativecommons.org/licenses/by/4.0/legalcode.txt`.
- README `## License` text:
  - Scripts and tests (`scripts/`, `tests/`): MIT.
  - Curated dataset (`data/`) and original documentation (README, CONTRIBUTING, archive notes): CC BY 4.0. "Curated dataset" means the selection, arrangement, categories, tags and original text. Facts about talks (titles, speakers, events) are not claimed.
  - The linked talks, videos, articles, books and repositories belong to their respective owners and are not covered by either licence.
- GitHub detects `LICENSE` as MIT. That is acceptable because the README states the dual scope.

### D9. Privacy scrub of committed text
Replace the real ID with `LLexampleLikedVideos000000` in:
- `tests/test_ingest.py`
- the three archived Phase 1 OpenSpec files
- `openspec/specs/bookmark-ingestion/spec.md`

The main spec is edited to match this change's MODIFIED "Canonicalise URLs" text, so syncing at archive time is a no-op for that line. The verification is a `git grep` of the working tree that finds nothing.

### D10. Phase 1 scripts
- `ingest_bookmarks.py`: path constants point at `archive/2017/`.
- `phase1_report.py`: paths updated; it is kept as a historical tool and still runs.
- The `tests/test_ingest.py` tests that read the archive are marked `skipif(not archive exists)`.

## Risks / Trade-offs

- [The playlist ID remains in git history] → Documented in `archive/2017/README.md` and the final report. Rewriting history is out of scope by your instruction.
- [GitHub's anchor algorithm changes, or headings gain punctuation] → Category names are fixed by the taxonomy, and a test asserts the anchors for every allowed category.
- [`uv.lock` adds noise when dependencies are bumped] → Acceptable for reproducibility, and it suits future CI.
- [Wide tables on mobile] → Five short columns, no URLs or tags, and platform labels only for useful alternatives. GitHub tables scroll sideways on narrow screens.
- [`beautifulsoup4` is now needed only for the archive] → It lives in the dev and linkcheck groups, not runtime.

## Migration Plan

All changes stay in the working tree for your review. Nothing is committed. The moves use `git mv` so git records renames. To roll back, discard the working-tree changes and restore the files with `git checkout`, which works because nothing is committed.
