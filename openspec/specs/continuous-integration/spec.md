# continuous-integration Specification

## Purpose

Automatically runs the repository's offline quality checks on pull requests and default-branch pushes, so malformed data, duplicates, a stale README and broken Python cannot pass. The checks are reproducible, read-only and independent of third-party sites.

## Requirements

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

### Requirement: Least privilege and supply-chain hardening
The workflow SHALL:
- declare `permissions: contents: read` and grant no write permission
- use the `pull_request` event and never `pull_request_target`
- require no repository secrets
- check out the code without persisting Git credentials
- pin every action to a full 40-character commit SHA of a verified release, with a comment naming that release version
- never interpolate pull-request metadata (titles, branch names, bodies) into shell commands

#### Scenario: Pinned actions
- **WHEN** any `uses:` line in the workflow is inspected
- **THEN** it references a full commit SHA followed by a version comment

#### Scenario: Fork pull request
- **WHEN** a pull request from a fork triggers the workflow
- **THEN** the job runs with a read-only token and no secrets, and the checked-out repository holds no stored credentials

### Requirement: Reproducible locked installation
The job SHALL install dependencies from the committed `pyproject.toml` and `uv.lock` with `uv sync --locked`. The install SHALL fail rather than update the lockfile when the two disagree.

The job SHALL NOT install:
- the `linkcheck` dependency group
- yt-dlp
- any package globally with pip

Dependency caching MAY be used. It SHALL be keyed on the lockfile.

#### Scenario: Stale lockfile
- **WHEN** `pyproject.toml` changes without a matching `uv.lock` update
- **THEN** the install step fails and no quality gate runs

#### Scenario: Link-check dependencies absent
- **WHEN** the environment has been installed
- **THEN** a dependency isolation step confirms that yt-dlp is not importable from the project's virtual environment, and fails otherwise

### Requirement: Required quality gates
After installation, the job SHALL run these gates, each as its own named step:
- lint (`ruff check .`)
- formatting (`ruff format --check .`)
- tests (`pytest -q`)
- dataset validation (`scripts/validate_data.py`)
- README freshness (`scripts/build_readme.py --check`)
- archive reconciliation (`scripts/validate_data.py --reconcile-bookmarks`)

#### Scenario: All gates present
- **WHEN** the job's steps are listed
- **THEN** each of the six gates appears as a separately named step

### Requirement: Gates are offline and fail the job
Each gate SHALL run through uv in offline, no-sync mode, so that it neither downloads nor changes the environment. Any non-zero exit SHALL fail the job. No gate SHALL be marked to continue on error.

#### Scenario: Gate failure fails the job
- **WHEN** any single gate exits non-zero and every other gate passes
- **THEN** the job and workflow conclude as failed

### Requirement: Gates run only on a ready environment, independently of each other
Every gate SHALL run only if the dependency isolation step succeeded and the run has not been cancelled. Because isolation runs only after checkout, toolchain setup and installation succeed, a failure in any of those steps skips every gate. A gate's failure SHALL NOT prevent the remaining gates from running, so one run reports every independent failure.

#### Scenario: Setup failure skips gates
- **WHEN** checkout, Python or uv setup, dependency installation or the isolation check fails
- **THEN** no gate runs and the job fails

#### Scenario: Independent failures all reported
- **WHEN** the lint gate fails
- **THEN** the formatting, tests, dataset validation, README freshness and archive reconciliation gates still run and report their own results

#### Scenario: Cancellation stops execution
- **WHEN** the run is cancelled, for example superseded by a newer push
- **THEN** no further gate starts

#### Scenario: Failure is identifiable
- **WHEN** the README freshness gate fails
- **THEN** the job fails and the failing step is the one named for README freshness

#### Scenario: Duplicate talk rejected
- **WHEN** a pull request adds a talk whose URL already exists
- **THEN** the dataset validation gate fails

#### Scenario: Invalid YAML rejected
- **WHEN** a data file is not valid YAML
- **THEN** the dataset validation gate fails

#### Scenario: Missing required field rejected
- **WHEN** a talk omits a required field
- **THEN** the dataset validation gate fails

#### Scenario: Stale README rejected
- **WHEN** a data file changes without regenerating `README.md`
- **THEN** the README freshness gate fails

#### Scenario: Lint violation rejected
- **WHEN** a Python file contains an unused import
- **THEN** the lint gate fails

#### Scenario: New talk without a bookmark accepted
- **WHEN** a valid new talk is added that has no 2017 bookmark, and the README is regenerated
- **THEN** every gate passes, including archive reconciliation

### Requirement: No dependence on external content
The quality gates SHALL NOT:
- validate external URLs
- call video-platform APIs
- fetch metadata from third-party sites

Network access SHALL be limited to checkout, toolchain setup and dependency installation. External link checking SHALL remain a separately invoked local command.

#### Scenario: Third-party outage
- **WHEN** YouTube or another linked site is unavailable
- **THEN** the CI result is unaffected

### Requirement: Historical archive excluded from formatting and lint
The repository's lint and formatting configuration SHALL exclude `archive/`, so that the gates never require changes to historical artefacts.

#### Scenario: Notebook untouched
- **WHEN** `ruff format --check .` runs
- **THEN** the archived 2017 notebook is not checked or reported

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
