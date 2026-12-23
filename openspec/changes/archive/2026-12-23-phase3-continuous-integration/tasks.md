# Tasks

## 1. Formatting baseline

- [x] 1.1 Add `extend-exclude = ["archive"]` under `[tool.ruff]` in `pyproject.toml` (D6). Verify: `ruff format --check .` no longer lists the notebook, and `uv lock --check` passes (lockfile unchanged).
- [x] 1.2 Run `uv run ruff format .` on the 7 project files (D6, D13). Save the formatting-only diff before any behaviour change. Verify: `ruff format --check .` and `ruff check .` pass, pytest passes, `git diff --stat` touches only the 7 listed files, and `git diff -w --ignore-blank-lines` shows only line-wrapping.

## 2. Clear invalid-YAML errors

- [x] 2.1 In `load_data`, convert only `yaml.YAMLError` into `DataError` with the path, line and column. In `validate_data.main` and `build_readme.main`, catch only `DataError`, print `ERROR: …` and return 1 (D9). Add tests with a broken temp data dir for both scripts, covering the path, line and column in the message and that other exceptions are not caught. Verify: the new tests pass, and no traceback appears when running against a broken copy.

## 3. README badge

- [x] 3.1 Add the `BADGE` constants (repository slug, workflow file, branch) to `scripts/build_readme.py` and render the badge on the line after the title (D8). Verify: the rendered output has the title, a blank line, the badge, a blank line, then the description.
- [x] 3.2 Update `tests/test_build_readme.py`. Replace the "no badges" assertion with: exactly one image link, it is the CI badge for `ci.yml` on `master`, it links to the workflow page, and it sits directly below the title. Verify: pytest passes.
- [x] 3.3 Regenerate `README.md`. Verify: `build_readme.py --check` passes, two consecutive builds are byte-identical, and `git diff README.md` shows only the badge lines.

## 4. Workflow

- [x] 4.1 Create `.github/workflows/ci.yml` per D1–D4 and D7:
  - name `CI`
  - triggers: `pull_request` and `push` on `master`, plus `workflow_dispatch`
  - top-level `permissions: contents: read`
  - concurrency
  - job `quality` on `ubuntu-latest` with `timeout-minutes: 10`
  - checkout with `persist-credentials: false`
  - setup-python 3.14
  - setup-uv 0.14.0 with a cache keyed on `uv.lock`
  - `UV_PYTHON_DOWNLOADS: never`
  - install with `uv sync --locked`
  - a dependency isolation step with `id: isolation` and the default condition. It runs through `uv run --no-sync`, so it checks the project `.venv`
  - six named gate steps, each with `if: ${{ !cancelled() && steps.isolation.outcome == 'success' }}`

  Verify: every `uses:` line is a 40-character SHA with a version comment; there is no `pull_request_target`, `secrets.`, `continue-on-error` or `github.event` in a `run:` block, and no `schedule`.
- [x] 4.2 Download a pinned actionlint release into a temp directory and verify its checksum (D11). Run it on `ci.yml`. Verify: zero findings. Nothing is added to the project.
- [x] 4.3 Verify the failure-condition logic (D12). Verify:
  - All six gates have the exact condition, and setup steps have no `if:`.
  - A temporary truth-table script covers setup failures, single and multiple gate failures, cancellation and all-pass. Its expected step and job outcomes all hold.

## 5. Contributor documentation

- [x] 5.1 Update `CONTRIBUTING.md`:
  - Bring the command list in line with CI: `ruff check .`, `ruff format --check .`, pytest, validate, `--reconcile-bookmarks`, build and `--check`.
  - Add a short "Continuous integration" section covering what runs automatically, the local equivalents, fixing a stale README (regenerate and commit), and why link checking is separate.
  - Note that removing a resource that came from a 2017 bookmark (the historical archive) needs an `excluded.yaml` entry with a reason. Adding new talks or removing ones added later doesn't.

  Verify: every command in the file runs successfully as written, and `test_contributing_example_entry_is_valid` passes.

## 6. Local verification

- [x] 6.1 Clean environment. In a fresh `mktemp -d` copy without `.venv`, run `uv sync --locked`, then run every CI gate command exactly as written in `ci.yml`. Verify: all exit 0, and `yt_dlp` is not importable.
- [x] 6.2 Run the CI-equivalent commands in the working tree: `uv run --locked` sync, the six gates, an idempotent README rebuild, and `openspec validate --all --strict`. Verify: all pass.
- [x] 6.3 Negative verification (D10). In separate temp copies, introduce:
  - a duplicate talk URL
  - invalid YAML in `data/talks.yaml`
  - a talk missing `title`
  - a data edit without regenerating the README
  - an unused import in `scripts/`

  Run the matching gate on each. Verify: each fails with a non-zero exit and a clear message, the working tree is unchanged (`git status` matches the pre-test state), and the temp copies are deleted.
- [x] 6.4 Review the final diff. Verify:
  - It contains no reports, temp files or unrelated changes.
  - `archive/` is unchanged.
  - `uv.lock` is unchanged.
  - No new talks or resources are added.

## Workflow follow-up

- Stop for owner review. Do not commit or push until approved.
- After approval: commit, push, and confirm the first remote `CI` run on GitHub before claiming CI passes.
- Archive `phase3-continuous-integration` with spec sync.
