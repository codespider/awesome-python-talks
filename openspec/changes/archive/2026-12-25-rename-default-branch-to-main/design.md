# Design

## Context

- `ci.yml` filters both `pull_request` and `push` on `branches: [master]`. For `pull_request` events, GitHub evaluates the workflow file from the PR's merge ref against the PR's **base** branch.
- The `protect-default-branch` ruleset targets `~DEFAULT_BRANCH`. It allows squash merges only, requires a PR, and requires an up-to-date `CI result` check. It names no branch, so it moves with the rename.
- The `standardise-ci-quality-gate` change is merged (PR #3) but still open. Task 3.1 is satisfied (PR #3 shows `quality` and `CI result` passing). Task 3.2, the cancellation of a superseded PR run, was never observed: PR #3 had a single run. Its delta modifies the same `Workflow triggers and shape` requirement this change modifies, so this change's delta is written against that change's text.

## Goals / Non-Goals

**Goals:** CI runs on this change's own PR, so `CI result` gates the merge. Nothing is left referencing `master` except history (archived changes and the 2017 archive). No OpenSpec change is left open.

**Non-Goals:** No transitional support for both branch names. No rewriting of archived change documents.

## Decisions

1. **Rename on GitHub first, then open the PR against `main`.** The PR's `ci.yml` says `branches: [main]` and its base is `main`, so CI triggers and the required `CI result` check reports.
   - *Alternative, PR against `master` first:* the PR's filter would be `[main]` with base `master`, so CI never runs, the required check never reports, and the merge is blocked.
   - *Alternative, temporary `[main, master]` filter:* this works, but needs a second cleanup PR.
   - *Gap:* between the rename and the merge, a push to `main` would not trigger CI. The ruleset only allows PR merges, and this PR is the only pending one, so nothing is lost.
2. **Use GitHub's rename API** (`POST /repos/{owner}/{repo}/branches/master/rename`) rather than pushing a new branch and deleting the old one. It keeps redirects, retargets open PRs and moves the ruleset target.
3. **Archive order inside the one PR:**
   1. Use the PR's first follow-up push, while CI is still running, to verify `standardise-ci-quality-gate` task 3.2.
   2. Archive that change, which syncs its delta into the main specs.
   3. Archive this change, which applies its delta on top of the synced specs.
   4. Merge after the final run passes.

   This keeps everything in one squash commit, as the ruleset requires, rather than in a follow-up PR.
4. **Local clone:** `git branch -m master main`, `git fetch origin`, `git branch -u origin/main main`, `git remote set-head origin -a`.

## Risks / Trade-offs

- [The rename is outward-facing and redirects only web and Git URLs] → External clones need the local commands above. This is a single-owner repository, so the impact is low.
- [Badge for `branch=main` shows "no status" until the first push run on `main`] → The squash merge triggers a push run immediately.
- [Superseded-run verification depends on timing: a run is about 30 s] → Push the follow-up commit right after the first run starts. If the run finishes first, push another commit and retry. Confirm with `gh run list --branch <branch>` that the earlier run's conclusion is `cancelled`.
- [Rollback] → Rename `main` back to `master` through the same API and revert the PR.
