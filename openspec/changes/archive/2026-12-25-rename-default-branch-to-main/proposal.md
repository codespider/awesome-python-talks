# Proposal: Rename the default branch to `main`

## Why

The owner wants the repository's default branch to be `main`, the current GitHub and Git convention, in place of `master`. The CI triggers, the README badge, the generator and the specs all name `master`, so renaming the branch on GitHub alone would stop CI from running and leave the badge pointing at a branch that no longer exists.

## What Changes

- Rename the GitHub default branch `master` to `main` with GitHub's rename feature. It redirects old links and retargets open PRs, and the `protect-default-branch` ruleset already targets `~DEFAULT_BRANCH`, so it follows the rename.
- CI triggers on pull requests to `main` and pushes to `main`.
- The generator's fixed branch becomes `main`, so the README badge shows the status of `main`. The README is regenerated and the test expectation updated.
- CONTRIBUTING.md names `main`.
- Housekeeping: the open change `standardise-ci-quality-gate` is archived after its outstanding hosted verification (cancelling a superseded PR run) is done on this change's PR. Its delta is synced into the main specs first, then this change's delta is applied on top of it. This change is also archived in the same PR, so no OpenSpec change is left open.
- Unchanged: the workflow jobs, gates, concurrency, permissions and action pins; the ruleset's rules; data; the archive.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `continuous-integration`: workflow triggers and cancellation scenarios name `main` instead of `master`.
- `readme-generation`: the CI status badge shows the `main` branch.

## Impact

- Code: `.github/workflows/ci.yml`, `scripts/build_readme.py`, `tests/test_build_readme.py`, regenerated `README.md`, `CONTRIBUTING.md`, and the main specs, via archiving.
- Hosted: the GitHub default branch is renamed, which redirects old URLs. Existing clones must rename their local branch and update their upstream.
- No changes to dependencies, data or the historical archive.
