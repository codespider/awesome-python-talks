# contribution-guidelines Specification

## Purpose

Sets out a short, lightweight process for proposing, correcting and reporting talks, so community contributions keep the dataset valid and the README current.

## Requirements

### Requirement: CONTRIBUTING.md covers the contribution process
`CONTRIBUTING.md` SHALL cover:
- inclusion criteria: high-quality technical Python presentations, preferring original or official recordings
- how to add or correct a talk by editing `data/talks.yaml`
- the talk schema, with one complete YAML example
- the allowed categories and the classification principles defined in `curated-dataset`
- how to report a broken link
- a policy rejecting promotional spam and duplicate submissions

#### Scenario: Contributor adds a talk
- **WHEN** a contributor follows CONTRIBUTING.md to add a talk
- **THEN** they know which file to edit, which fields are required, how to mark unknown values as null, and which category values are allowed

#### Scenario: Spam and duplicates
- **WHEN** a submission is promotional or duplicates an existing talk
- **THEN** CONTRIBUTING.md states it will not be accepted

#### Scenario: Contributor classifies a keynote
- **WHEN** a contributor adds a keynote about testing
- **THEN** CONTRIBUTING.md tells them to use the Testing & Code Quality category with a `keynote` tag, and not to change the official title

### Requirement: Documented commands are the real commands
CONTRIBUTING.md SHALL document:
- the offline commands for linting, checking formatting, running the tests, validating the data, and regenerating and checking the README
- the separate, opt-in link-check command

Each command SHALL run as written from a fresh clone with `uv` installed. The offline commands SHALL be the same commands the CI workflow runs, apart from uv's offline/no-sync flags.

#### Scenario: Commands run as written
- **WHEN** each documented offline command is copied into a shell at the repository root
- **THEN** it runs successfully on the current data

#### Scenario: Local checks match CI
- **WHEN** a contributor runs the documented offline commands and they all pass
- **THEN** the CI quality gates pass on the same commit

### Requirement: Lightweight process
CONTRIBUTING.md SHALL be short. It SHALL NOT require contributor licence agreements, issue templates or tooling beyond `uv`.

#### Scenario: Minimal requirements
- **WHEN** a contributor reads CONTRIBUTING.md
- **THEN** the only tool they need to install is `uv`

### Requirement: Continuous integration explained
CONTRIBUTING.md SHALL have a short section that explains:
- which checks run automatically on pull requests
- how to run the same checks locally
- how to regenerate the README and fix a stale-README failure
- why external link validation is not part of CI

#### Scenario: Stale README failure
- **WHEN** a contributor's pull request fails the README freshness check
- **THEN** CONTRIBUTING.md tells them to run the regeneration command and commit the updated `README.md`

#### Scenario: Link checking outside CI
- **WHEN** a contributor asks why broken links are not caught in CI
- **THEN** CONTRIBUTING.md explains that third-party availability is unreliable and checked separately on demand
