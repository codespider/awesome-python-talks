# Tasks

## 1. Specification

- [x] 1.1 Write the proposal and `continuous-integration` delta and verify with `openspec validate standardise-ci-quality-gate --strict`

## 2. Workflow

- [x] 2.1 Replace the ref-keyed concurrency group with the per-pull-request group (`cancel-in-progress` only for `pull_request`); verify with `actionlint` and by evaluating the expressions for two commits on one PR, two PRs, same-named fork branches, two `master` pushes and two dispatches
- [x] 2.2 Add the `ci-result` job (`needs: [quality]`, `if: ${{ always() }}`, `permissions: {}`, 5-minute timeout); run its step script verbatim against success, failure, cancelled, skipped, null, missing, empty and unexpected fixtures and confirm only success passes
- [x] 2.3 Add one sentence on `CI result` and cancellation to the CONTRIBUTING.md CI section
- [x] 2.4 Run the existing gates locally (`ruff check .`, `ruff format --check .`, `pytest -q`, `scripts/validate_data.py`, `scripts/build_readme.py --check`, `scripts/validate_data.py --reconcile-bookmarks`) and `git diff --check`; confirm no data, README or archive file changed

## 3. Hosted verification (after a pull request is opened)

- [x] 3.1 Confirm the PR shows `quality` and a check named exactly `CI result`, both passing
- [x] 3.2 Push a genuine follow-up commit while CI runs and confirm the earlier run is cancelled and the new commit receives a full run
