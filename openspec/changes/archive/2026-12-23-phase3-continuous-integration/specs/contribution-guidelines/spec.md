# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
