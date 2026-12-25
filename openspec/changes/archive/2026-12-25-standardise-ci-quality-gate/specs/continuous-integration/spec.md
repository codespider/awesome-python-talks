## MODIFIED Requirements

### Requirement: Workflow triggers and shape
The repository SHALL define one GitHub Actions workflow named `CI` in `.github/workflows/ci.yml`.

It SHALL run on:
- pull requests targeting the default branch (`master`)
- pushes to the default branch
- manual dispatch

It SHALL have:
- a job named `quality` on an Ubuntu GitHub-hosted runner
- one Python version that satisfies `requires-python`, with no matrix
- a `quality` timeout of 10 minutes
- an aggregate `CI result` job and no other jobs

It SHALL NOT run on a schedule or use path filters.

#### Scenario: Pull request runs CI
- **WHEN** a pull request targeting `master` is opened or updated
- **THEN** the `CI` workflow runs the `quality` job once, followed by `CI result`

#### Scenario: Documentation-only pull request
- **WHEN** a pull request changes only Markdown files
- **THEN** the `CI` workflow still runs and reports `CI result`

#### Scenario: No scheduled runs
- **WHEN** the workflow triggers are inspected
- **THEN** they are exactly `pull_request` (default branch), `push` (default branch) and `workflow_dispatch`

### Requirement: Superseded runs are cancelled
The workflow SHALL group pull request runs by workflow and pull request number, and a newer run SHALL cancel the in-progress or pending run of the same pull request. Pushes to `master`, manual dispatches and runs for different pull requests SHALL NOT cancel one another.

#### Scenario: New push to an open PR
- **WHEN** a second commit is pushed to a PR while the first run is still in progress
- **THEN** the first run is cancelled and the second run continues

#### Scenario: Two pushes to master
- **WHEN** two commits are pushed to `master` in quick succession
- **THEN** both runs complete and neither is cancelled

#### Scenario: Two manual runs
- **WHEN** the workflow is dispatched twice
- **THEN** neither run cancels the other

#### Scenario: Different pull requests
- **WHEN** two pull requests, including ones from forks with the same branch name, are updated together
- **THEN** neither pull request's run cancels the other's

## ADDED Requirements

### Requirement: Aggregate CI result
The workflow SHALL provide a job named `CI result` that depends on `quality`, runs even when `quality` did not succeed, and succeeds only when `quality` succeeded. It SHALL fail when the result is failed, cancelled, skipped, missing, empty or anything else, and SHALL name the unsuccessful job. It SHALL need no checkout, dependency installation, third-party action or token permission, and SHALL time out within five minutes.

#### Scenario: Quality passes
- **WHEN** the `quality` job succeeds
- **THEN** `CI result` succeeds

#### Scenario: Quality fails or is cancelled
- **WHEN** the `quality` job fails, is cancelled or is skipped
- **THEN** `CI result` fails and its log names `quality`

#### Scenario: Superseded run is not a pass
- **WHEN** a run is cancelled because a newer commit superseded it
- **THEN** that run's `CI result` is not successful
