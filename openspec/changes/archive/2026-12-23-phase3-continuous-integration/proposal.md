# Proposal

## Why

The dataset, its validation and the README generator are offline, deterministic, and run from documented `uv` commands. Nothing runs them automatically yet. As a result, a pull request with a malformed or duplicate entry, a stale README, or broken Python can be merged without anyone running those commands. A small CI workflow closes that gap without depending on third-party sites being reachable.

## What Changes

- Add `.github/workflows/ci.yml` (workflow `CI`, job `quality`):
  - **Triggers:** pull requests to `master`, pushes to `master`, and `workflow_dispatch`.
  - **Runner and Python:** one Ubuntu runner with one Python version and no matrix.
  - **Concurrency:** a newer run cancels the older run for the same PR or branch.
  - **Timeout:** 10 minutes.
  - **Permissions:** `contents: read`; no secrets.
  - **Checkout:** git credentials are not persisted.
  - **Actions:** pinned to full commit SHAs, with a version comment on each line.
- Install dependencies with `uv sync --locked` (default `dev` group only; the `linkcheck` group is never installed).
- Run each quality gate as its own named step with `--offline --no-sync`:
  - lint
  - formatting check
  - tests
  - dataset validation
  - README freshness
  - archive reconciliation
- **Enforce Ruff formatting.**
  - Today `ruff format --check .` fails on 7 project files. Formatting them changes 73 lines and removes 26, and the changes are only line-wrapping.
  - These files would be reformatted:
    - `scripts/check_links.py`
    - `scripts/ingest_bookmarks.py`
    - `scripts/phase1_report.py`
    - `scripts/validate_data.py`
    - `tests/test_build_readme.py`
    - `tests/test_check_links.py`
    - `tests/test_ingest.py`
  - Exclude `archive/` from Ruff so the historical notebook is never reformatted.
- Add one clickable CI status badge directly below the README title. It is rendered by the generator, and the generator tests are updated.
- Add a short "Continuous integration" section to `CONTRIBUTING.md`. Bring its command list in line with the CI commands.
- **No schedules or link checks.** There are no scheduled workflows, no external link checks, no automatic commits or PRs, and no deployment. Repository settings and branch protection are not changed. No talks are added.

## Capabilities

### New Capabilities
- `continuous-integration`: the automated quality workflow. It covers triggers, permissions and supply-chain hardening, reproducible locked installs, the offline quality gates, and the exclusion of external link checks.

### Modified Capabilities
- `readme-generation`:
  - The README structure gains a single CI status badge below the title.
  - Restrained presentation allows exactly that one badge and no others.
- `contribution-guidelines`:
  - CONTRIBUTING.md explains which checks run automatically and how to run them locally.
  - It explains how to fix a stale README failure and why link checking is separate.
  - Its documented commands match the commands CI runs.

## Impact

- **New:** `.github/workflows/ci.yml`.
- **Changed:**
  - `scripts/build_readme.py`: badge.
  - `tests/test_build_readme.py`: badge tests replace the "no badges" assertion.
  - `README.md`: regenerated.
  - `CONTRIBUTING.md`.
  - `pyproject.toml`: Ruff `extend-exclude = ["archive"]`.
  - The seven files listed above: formatting only, with no behaviour change.
- **Dependencies:** no new Python dependencies, and `uv.lock` is unchanged. CI uses three official or vendor actions: `actions/checkout`, `actions/setup-python` and `astral-sh/setup-uv`.
- **Remote:** the workflow only runs once it is pushed to GitHub. Local verification uses the same commands, plus actionlint if it can be run locally.
