# Tasks

## 1. Specification

- [x] 1.1 Validate the proposal and the `continuous-integration` and `readme-generation` deltas with `openspec validate rename-default-branch-to-main --strict`

## 2. Code and documentation

- [x] 2.1 Create a feature branch from `master`. Change both trigger filters in `.github/workflows/ci.yml` to `branches: [main]`, then verify with `actionlint` and `rg -n master .github`, which should find nothing
- [x] 2.2 Set `DEFAULT_BRANCH = "main"` in `scripts/build_readme.py`, update the badge assertion in `tests/test_build_readme.py`, and regenerate `README.md`. Verify with `pytest -q` and `scripts/build_readme.py --check`, and confirm the README diff is only the badge line
- [x] 2.3 Change the two `master` mentions in `CONTRIBUTING.md` to `main`, then verify with `rg -n '\bmaster\b' CONTRIBUTING.md`, which should find nothing
- [x] 2.4 Run all local gates (`ruff check .`, `ruff format --check .`, `pytest -q`, `scripts/validate_data.py`, `scripts/build_readme.py --check`, `scripts/validate_data.py --reconcile-bookmarks`) and `git diff --check`, and commit

## 3. Rename on GitHub

- [x] 3.1 Rename `master` to `main` with `gh api -X POST repos/codespider/awesome-python-talks/branches/master/rename -f new_name=main`. Verify that `gh repo view --json defaultBranchRef` reports `main` and that the `protect-default-branch` ruleset still targets `~DEFAULT_BRANCH`
- [x] 3.2 Update the local clone (`git branch -m master main`, `git fetch origin`, `git branch -u origin/main main`, `git remote set-head origin -a`), then verify that `git branch -vv` shows `main` tracking `origin/main`

## 4. Pull request and hosted verification

- [x] 4.1 Rebase the feature branch onto `origin/main`, push it, and open a PR against `main`. Verify that the PR shows `quality` and `CI result` running
- [x] 4.2 While the first run is in progress, push a follow-up commit that ticks `standardise-ci-quality-gate` tasks 3.1 and 3.2. Verify with `gh run list --branch <branch>` that the earlier run concluded `cancelled` and the new run completes. If the earlier run finished first, retry

## 5. Archive open changes

- [x] 5.1 Archive `standardise-ci-quality-gate` (`openspec archive standardise-ci-quality-gate --yes`). Verify that `openspec/specs/continuous-integration/spec.md` now contains the `Aggregate CI result` requirement, and commit
- [x] 5.2 Tick tasks 1.1–5.1 and archive this change (`openspec archive rename-default-branch-to-main --yes`). Verify that `openspec list` shows no active changes, that `openspec validate --specs --strict` passes, and that `rg -n master openspec/specs` finds nothing. Then commit and push

## Workflow follow-up

- Wait for `CI result` to pass on the final commit, then squash-merge the PR (`gh pr merge --squash --delete-branch`). Then confirm that the push run on `main` passes and the README badge resolves.
- Pull `main` locally and verify that the working tree is clean.
