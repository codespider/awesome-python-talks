# Spec Delta

## ADDED Requirements

### Requirement: External link checking is explicit and dataset-scoped
External link validation SHALL run only when invoked directly. It SHALL NOT run as part of dataset validation, README generation or the unit test suite. By default its inputs SHALL be the URLs in `data/*.yaml`: every `url`, every `alternative_urls` entry and every `replaced_by`. It SHALL NOT read historical artefacts unless explicitly asked to.

#### Scenario: Validation and README stay offline
- **WHEN** dataset validation or README generation runs
- **THEN** no link check is performed and no network request is made

#### Scenario: Default inputs
- **WHEN** the link checker is invoked with no arguments
- **THEN** it checks exactly the set of URLs referenced in `data/*.yaml`

### Requirement: Unit tests never use the network
Tests for link classification and checking SHALL replace every network interaction with test doubles: HTTP fetches and video-platform metadata lookups.

#### Scenario: Offline test run
- **WHEN** the test suite runs with networking unavailable
- **THEN** every test passes, and no real HTTP or yt-dlp request is attempted

#### Scenario: Mocked platform responses
- **WHEN** a mocked HTTP layer returns 404 twice for a URL
- **THEN** the checker reports `removed`, and when it returns 403 the checker reports `restricted`
