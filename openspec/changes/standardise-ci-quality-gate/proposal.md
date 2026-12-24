# Proposal: Standardise the CI quality gate

## Why

The owner's repositories are moving to one reusable branch protection ruleset that requires a single check named `CI result`, so this repository needs that check. Its current concurrency group is keyed on the ref and always cancels. As a result, two quick pushes to `master`, or two manual runs, cancel each other and leave a commit unverified.

## What Changes

- Add a `CI result` job that depends on `quality` and succeeds only when `quality` succeeded. It fails closed on any other or missing result and names the failing job.
- Change concurrency so that only superseded runs of the same pull request are cancelled. Pushes to `master` and manual runs each get their own group and are never cancelled.
- Add one sentence to the CONTRIBUTING.md CI section about `CI result` and cancellation.
- Unchanged: triggers, the `quality` job and all six gates, dependency isolation, the offline policy, action pins and the `master` default branch. Live link checking stays out of CI.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `continuous-integration`: the workflow shape (the added aggregate job), the cancellation policy, and a new aggregate-result requirement.

## Impact

- `.github/workflows/ci.yml` and one sentence in `CONTRIBUTING.md`.
- No changes to data, the generated README, the banner, the archive, scripts, tests, dependencies or the lockfile.
- Hosted: branch protection can require `CI result` instead of the current job check `quality`.
