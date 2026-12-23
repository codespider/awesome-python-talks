# contribution-guidelines Specification

## Purpose

Sets out a short, lightweight process for proposing, correcting and reporting talks, so community contributions keep the dataset valid and the README current.

## Requirements

### Requirement: CONTRIBUTING.md covers the contribution process
`CONTRIBUTING.md` SHALL cover:
- inclusion criteria: high-quality technical Python presentations, preferring original or official recordings
- how to add or correct a talk by editing `data/talks.yaml`
- the talk schema, with one complete YAML example
- how to report a broken link
- a policy rejecting promotional spam and duplicate submissions

#### Scenario: Contributor adds a talk
- **WHEN** a contributor follows CONTRIBUTING.md to add a talk
- **THEN** they know which file to edit, which fields are required, how to mark unknown values as null, and which category values are allowed

#### Scenario: Spam and duplicates
- **WHEN** a submission is promotional or duplicates an existing talk
- **THEN** CONTRIBUTING.md states it will not be accepted

### Requirement: Documented commands are the real commands
CONTRIBUTING.md SHALL document:
- the offline commands for running the tests, validating the data, and regenerating and checking the README
- the separate, opt-in link-check command

Each command SHALL run as written from a fresh clone with `uv` installed. The offline commands SHALL be usable unchanged in a future CI workflow.

#### Scenario: Commands run as written
- **WHEN** each documented offline command is copied into a shell at the repository root
- **THEN** it runs successfully on the current data

### Requirement: Lightweight process
CONTRIBUTING.md SHALL be short. It SHALL NOT require contributor licence agreements, issue templates or tooling beyond `uv`.

#### Scenario: Minimal requirements
- **WHEN** a contributor reads CONTRIBUTING.md
- **THEN** the only tool they need to install is `uv`
