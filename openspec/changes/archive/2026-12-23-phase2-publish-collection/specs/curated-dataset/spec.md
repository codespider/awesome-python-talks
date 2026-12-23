# Spec Delta

## MODIFIED Requirements

### Requirement: Exclusions dataset schema
`data/excluded.yaml` SHALL be a YAML list of curator decisions not to publish a resource. Each entry SHALL have exactly these keys: `url` (the excluded resource's canonical URL), `reason` (a concise, non-empty string), and `replaced_by` (null, or a URL that appears as a `url` or alternative URL in `talks.yaml` or `resources.yaml`).

#### Scenario: Non-resource excluded
- **WHEN** the YouTube search-results bookmark is excluded
- **THEN** `excluded.yaml` has an entry with its canonical URL, a reason, and `replaced_by: null`

#### Scenario: Dead link replaced
- **WHEN** an old pyvideo.org URL is dead and the same recording is found at a new URL
- **THEN** `excluded.yaml` has an entry for the old URL whose `replaced_by` is a URL present in `talks.yaml`

#### Scenario: Dangling replacement rejected
- **WHEN** `replaced_by` names a URL that is in neither `talks.yaml` nor `resources.yaml`
- **THEN** validation fails and names the entry

#### Scenario: Moved resource later excluded
- **WHEN** a bookmarked URL that redirected to a new address is excluded by curator decision
- **THEN** a single entry for the bookmarked URL records `replaced_by: null`, and its reason mentions both the exclusion rationale and the new address

### Requirement: Curation data covers every original bookmark
When bookmark reconciliation is explicitly requested, every canonical URL in `archive/2017/book_marks.html` SHALL appear in exactly one place: a talk's `url` or `alternative_urls`, a resource's `url`, or an `excluded.yaml` entry's `url`. Coverage SHALL be checkable from the archived export and `data/` alone.

#### Scenario: Full coverage
- **WHEN** reconciliation compares the canonical URLs of the 56 bookmarks against `data/`
- **THEN** every URL is covered once, and the check reports 56/56

#### Scenario: Missing bookmark detected
- **WHEN** a bookmark's canonical URL appears in none of the three files
- **THEN** reconciliation fails and names the source index

#### Scenario: New contributions need no bookmark
- **WHEN** a contributor adds a talk that was never bookmarked
- **THEN** default validation and reconciliation both accept it

### Requirement: Dataset validation is independent of reports
Default dataset validation SHALL read only `data/`. It SHALL NOT read `reports/` or `archive/`, and SHALL NOT use the network. It SHALL pass or fail the same way whether or not those directories exist.

#### Scenario: Validate without reports
- **WHEN** `reports/` is absent and validation runs
- **THEN** validation completes with the same result as when `reports/` is present

#### Scenario: Validate without historical artefacts
- **WHEN** `archive/` is absent and default validation runs
- **THEN** validation completes with the same result

#### Scenario: Validate offline
- **WHEN** validation runs with no network access
- **THEN** it completes and makes no network request

### Requirement: Datasets are valid and internally consistent
All three files SHALL parse as YAML and match their schemas. No URL SHALL appear more than once across `talks.yaml` and `resources.yaml`, counting `url` and `alternative_urls`, or more than once as a `url` in `excluded.yaml`. No URL in `excluded.yaml` SHALL also appear in `talks.yaml` or `resources.yaml`. Every URL SHALL be absolute `https`/`http`. Talks SHALL be sorted by category, then title. Resources SHALL be sorted by type, then title. Exclusions SHALL be sorted by URL.

#### Scenario: Duplicate URL detected
- **WHEN** the same canonical URL appears in two entries
- **THEN** the consistency check fails and names both entries

#### Scenario: Excluded URL published
- **WHEN** a URL listed in `excluded.yaml` is also a talk or resource URL
- **THEN** the consistency check fails and names the entry

#### Scenario: Clean run
- **WHEN** the consistency check runs on the final datasets
- **THEN** it reports zero errors

## REMOVED Requirements

### Requirement: Dataset scope limited to original bookmarks
**Reason**: The collection now accepts community contributions, so new talks will not trace back to the 2017 bookmarks. The original bookmarks are still traced through the reconciliation requirement.
**Migration**: Inclusion criteria move to `CONTRIBUTING.md` (capability `contribution-guidelines`). Bookmark-to-entry tracing is still checked by "Curation data covers every original bookmark" under `--reconcile-bookmarks`.
