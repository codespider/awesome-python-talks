# Design

## Context

- **Repository:** `codespider/awesome-python-talks`. The default branch is `master`, confirmed with `git ls-remote --symref origin HEAD`. There is no `.github/` directory yet.
- **Tooling:** `pyproject.toml` is a non-package uv project with `requires-python >=3.10`.
  - Runtime dependency: `pyyaml`.
  - `dev` group: pytest, beautifulsoup4 and ruff. uv installs it by default.
  - `linkcheck` group: yt-dlp. It is opt-in.
  - `uv.lock` is committed. It was produced locally with uv 0.14.0 and CPython 3.14.
- **Offline commands** (they all pass today):
  - `ruff check .`
  - `pytest`: a session fixture blocks sockets.
  - `validate_data.py`: data only.
  - `build_readme.py --check`
  - `validate_data.py --reconcile-bookmarks`: reads `archive/2017/book_marks.html` and needs bs4, which is in the dev group.
- **Formatting:** `ruff format --check .` fails on 7 project files (73 lines added, 26 removed, only line-wrapping). It also fails on 8 cells of `archive/2017/parse_video_links.ipynb`.
- **Invalid YAML:** it already makes `validate_data.py` exit non-zero, but as an uncaught `yaml.YAMLError` traceback rather than an `ERROR:` line.

## Goals / Non-Goals

**Goals:**
- One fast, read-only job that mirrors the documented local commands.
- Each check is a separately named step.

**Non-Goals:**
- A Python version matrix.
- Coverage.
- Caching beyond uv's own.
- Reusable or composite actions.
- Problem matchers or annotations.
- Any change to `check_links.py`.

## Decisions

**D1. Pinned actions (verified on 2026-12-23).** The `uses:` lines are:

```
actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1   # v7.0.1
actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0  # v7.1.0
astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951   # v10.4.2
```

- **How they were verified:** each SHA is the latest release tag. The GitHub API and `git ls-remote` agree on it, and GitHub reports the commit as verified.
- **Rejected:** floating major tags such as `@v7`, because a tag can be moved.

**D2. Python and uv versions.**
- **Python:** `actions/setup-python` installs Python 3.14, the version the lockfile was resolved and tested with locally. `requires-python >=3.10` is satisfied.
- **Interpreter choice:** `UV_PYTHON_DOWNLOADS: never` makes uv use that interpreter instead of downloading its own.
- **uv:** setup-uv pins `version: "0.14.0"`, matching local development, so lockfile handling is the same everywhere. A uv upgrade then becomes a deliberate one-line change.
- **Rejected:** letting setup-uv install Python. The brief asks for the official setup-python action.

**D3. Installation and caching.**
- **Install:** `uv sync --locked`. It installs the project plus the default `dev` group and never `linkcheck`. It fails if `uv.lock` is stale.
- **Cache:** setup-uv `enable-cache: true` with `cache-dependency-glob: uv.lock`. setup-python caching stays off, because pip is not used.
- **Dependency isolation step** (`id: isolation`, default success condition): runs `uv run --offline --no-sync python -c …` and fails if `yt_dlp` can be found. Running through `uv run --no-sync` means the check uses the project's `.venv` interpreter, not the runner's system Python. The step also prints `sys.prefix` so the log shows which environment was checked.

**D4. Gate commands.** The six steps run `uv run --offline --no-sync <cmd>`:

1. Lint: `ruff check .`
2. Formatting: `ruff format --check .`
3. Tests: `pytest -q`
4. Dataset validation: `python scripts/validate_data.py`
5. README freshness: `python scripts/build_readme.py --check`
6. Archive reconciliation: `python scripts/validate_data.py --reconcile-bookmarks`

Failure handling:
- **Setup chain:** checkout, setup-python, setup-uv, `uv sync --locked` and the isolation step keep the default `success()` condition. Any failure skips everything after it.
- **Gates:** every one of the six gates uses `if: ${{ !cancelled() && steps.isolation.outcome == 'success' }}`.
  - `steps.isolation.outcome` is only `success` if isolation ran and passed. Isolation runs only when every earlier step succeeded, so a setup, install or isolation failure leaves it `skipped` or `failure`, and every gate is skipped.
  - A failed gate doesn't change `steps.isolation.outcome`. Because the condition contains a status function (`!cancelled()`), Actions doesn't add its implicit `success()`, so later gates still run after an earlier gate fails.
  - When the run is cancelled, `!cancelled()` is false and no further gate starts.
  - Each gate is a normal `run:` step under `bash -e`. A non-zero exit marks the step failed, and that fails the job.
- **Rejected:**
  - `!cancelled()` alone, because gates would then run after a failed install.
  - `always()`, because it ignores cancellation.
  - `continue-on-error`, because it suppresses failures.

**D5. Include archive reconciliation as a gate.**
- **Current behaviour:** a new talk with no bookmark is valid, and there is a test for this. The check only fails if one of the 56 historical bookmarks no longer maps to a talk, resource, alternative URL or `excluded.yaml` entry.
- **Fit for future additions:** the check never fails because something was added. It fails only if a 2017 resource is dropped without an entry in `excluded.yaml`. That enforces the "do not discard silently" rule from Phase 1.
- **Cost:** it is offline and fast, and it uses bs4 from the dev group.

**D6. Formatting.**
- Add `extend-exclude = ["archive"]` under `[tool.ruff]`, so neither lint nor formatting touches historical artefacts. The notebook currently passes lint, so nothing that is checked today stops being checked.
- Run `ruff format` once on the 7 project files. The diff is limited to line-wrapping.
- **Rejected:** adding no formatting gate, because the brief requires one.

**D7. Concurrency.**
- `group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` with `cancel-in-progress: true`.
- The group is evaluated by Actions and never reaches a shell, so the untrusted-input rule is satisfied.
- No step uses `github.event.*` or `github.head_ref` in a `run:` script.

**D8. Badge.**
- The generator adds `BADGE` right after the title:
  ```
  [![CI](https://github.com/codespider/awesome-python-talks/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/codespider/awesome-python-talks/actions/workflows/ci.yml)
  ```
- The repository slug, workflow file and branch are module constants, not values detected from git, so output stays deterministic in forks and in CI.
- `test_fixed_sections_and_restraint` changes from "no badges" to "exactly one image, the CI badge, directly below the title, linking to the workflow".

**D9. Clear invalid-YAML errors.**
- `load_data` catches only `yaml.YAMLError` around `yaml.safe_load` and re-raises it as `DataError(ValueError)` whose message is `<relative path>:<line>:<column>: invalid YAML: <problem>`. Line and column are 1-based and come from the error's `problem_mark` when it has one; otherwise only the path is shown.
- `validate_data.main` and `build_readme.main` catch `DataError` only (`build()` also raises it for validation errors instead of a bare `ValueError`). They print `ERROR: …` and exit 1, matching the existing error format.
- Programming errors (`TypeError`, `KeyError` and so on) are not caught and still show a traceback.
- Unit tests cover this.

**D10. Negative verification.** This is done in `mktemp -d` copies of the repository and nothing broken goes into the working tree:
- a duplicate talk
- invalid YAML
- a missing `title`
- a stale README after a data edit
- an unused import

Each run records the failing command and exit code. The permanent suite already covers duplicates, the missing field and stale README at unit level. It gains the invalid-YAML test from D9 and nothing count-dependent.

**D11. actionlint.**
- Download a specific actionlint release binary for darwin-arm64 into a temp directory. Verify it against the release's published checksums file and pin the version in the command used.
- Run it once on `.github/workflows/ci.yml`. It is not added to the project and is not referenced by CI.
- Use generic YAML parsing only as a last resort, and report it if that happens.

**D12. Failure-condition verification.** The gate condition is verified in three ways:
1. **Static:** actionlint validates the expressions. A check confirms that all six gates have the exact condition and that no setup step has an `if:`.
2. **Truth table:** a small temporary script models GitHub's step-status rules. It covers:
   - failure at each setup step
   - failure of one gate
   - failure of several gates
   - cancellation mid-run
   - all passing

   For each case it asserts which steps run and the job result.
3. **Remote:** the first real run on GitHub confirms the behaviour. This is listed as outstanding remote verification.

This uses no new tooling, and the script is not committed.

**D13. Formatting kept separate.** Formatting (tasks 1.x) is applied and verified first, and its diff is recorded before any behaviour change. The final report suggests two commits: `style:` for the formatting-only changes, then `ci:`/`feat:` for the behaviour changes. That split is for the owner to approve.

## Risks / Trade-offs

- **Pinned SHAs go stale** → No Dependabot (out of scope). Version comments make manual bumps easy.
- **Pinning uv 0.14.0 diverges from contributors' newer uv** → The lockfile format is stable. A mismatch shows up as a `--locked` failure, which is the intended signal.
- **The badge shows "no status" until the first run on `master`** → This is expected. It resolves after the merge.
- **Later gates run after an earlier gate fails** → This is intentional, so all failures are visible at once. The gates are independent, and the job still fails.
- **The reconcile gate could surprise a contributor who removes a 2017 talk** → CONTRIBUTING.md says removals need an `excluded.yaml` entry with a reason.

## Migration Plan

Merge, and the workflow starts on the next PR or push to `master`. To roll back, delete `.github/workflows/ci.yml`. No settings or branch protection change.
