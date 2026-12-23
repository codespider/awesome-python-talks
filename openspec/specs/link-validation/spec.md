# link-validation Specification

## Purpose

Checks whether each curated resource can still be reached and labels it with a status. Real removal is kept separate from transient or bot-protection failures, so that live links are never discarded by mistake.

## Requirements

### Requirement: Classify availability with a fixed status set
Each unique URL (primary and alternative) SHALL get exactly one status: `available`, `redirected`, `removed`, `private`, `restricted`, `temporarily_unavailable`, or `unverified`. The evidence SHALL be recorded with it: HTTP code, final URL, or platform message.

#### Scenario: Live video
- **WHEN** a YouTube video's public metadata can be fetched
- **THEN** its status is `available`

#### Scenario: Redirect to a new location
- **WHEN** a URL answers with a permanent redirect to a different resource location (e.g. pyvideo.org old paths)
- **THEN** its status is `redirected`, the final URL is recorded, and the final URL is itself checked

#### Scenario: Private video
- **WHEN** the platform reports the video as private
- **THEN** its status is `private`

### Requirement: Never treat blocking as removal
HTTP 401/403, HTTP 429, CAPTCHA or bot-challenge pages, and consent interstitials SHALL NOT produce `removed`. They SHALL produce `restricted`, `temporarily_unavailable` or `unverified`. Only an explicit platform statement (e.g. "Video unavailable", "removed by the uploader", account terminated) or a consistent 404/410 SHALL produce `removed`.

#### Scenario: Rate limited
- **WHEN** a request returns HTTP 429
- **THEN** the status is `temporarily_unavailable`, not `removed`

#### Scenario: Bot protection
- **WHEN** a site returns HTTP 403 or a challenge page
- **THEN** the status is `restricted` or `unverified`, and the item is listed for manual review

#### Scenario: Network failure
- **WHEN** a request times out or the connection fails after retries
- **THEN** the status is `unverified`

### Requirement: Keep validation results out of the curated dataset
Validation results SHALL be written only under the git-ignored `reports/` directory. No file in `data/` SHALL contain HTTP statuses, check results or check timestamps. No committed script SHALL read its input from `reports/`.

#### Scenario: Dataset free of transient fields
- **WHEN** the curated YAML files are inspected
- **THEN** they contain no status codes, availability flags or check dates

#### Scenario: Results are local only
- **WHEN** link validation has run
- **THEN** its output exists under `reports/`, and `git status` does not list it

### Requirement: Seek equivalent recordings for unavailable talks
For each talk whose primary URL is `removed` or `private`, the curator SHALL search public, legitimate sources for the same recording: official conference channels, pyvideo.org, archive.org and the speaker's own pages. A replacement SHALL be accepted only when the speaker, title and event match. Each accepted replacement SHALL be recorded permanently in `data/excluded.yaml`, with the dead URL and `replaced_by` set to the new URL.

#### Scenario: Official re-upload found
- **WHEN** a removed video's talk is found on the official conference channel with the same speaker, title and event
- **THEN** that URL becomes the primary URL, the dead URL is recorded in `data/excluded.yaml` with `replaced_by` pointing to it, and the report lists the replacement

#### Scenario: Only a similar talk exists
- **WHEN** the only candidate is the same speaker giving a different talk, or another speaker on the same topic
- **THEN** no replacement is made, and the talk is flagged for manual review

### Requirement: Respectful, credential-free checking
Validation SHALL use only unauthenticated public endpoints and pages. It SHALL NOT need API keys or browser sessions. It SHALL rate-limit requests to each host.

#### Scenario: No credentials required
- **WHEN** validation runs on a clean machine with no tokens or cookies configured
- **THEN** it completes and produces a status for every URL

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
