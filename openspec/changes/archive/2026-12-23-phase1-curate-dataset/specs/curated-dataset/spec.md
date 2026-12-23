# Spec Delta

## Purpose

Defines the permanent, human-editable dataset of curated Python talks, non-video resources and exclusion decisions. This dataset is the single source for generating the README in later phases, and it records every curation decision.

## ADDED Requirements

### Requirement: Talks dataset schema
`data/talks.yaml` SHALL be a YAML list. Each entry SHALL have exactly these keys, in this order: `title` (string), `speakers` (list of strings, may be empty), `event` (string or null), `year` (integer or null), `duration_seconds` (integer or null), `category` (string), `tags` (list of strings), `url` (string), `alternative_urls` (list of strings).

#### Scenario: Valid talk entry
- **WHEN** a talk entry is parsed
- **THEN** it has all nine keys, with the stated types, and no others

#### Scenario: Unknown speaker
- **WHEN** the speaker of a talk cannot be found in public sources
- **THEN** `speakers` is an empty list, and the talk appears in the report's missing-metadata list

### Requirement: Resources dataset schema
`data/resources.yaml` SHALL be a YAML list of non-video resources. Each entry SHALL have exactly these keys: `title` (string), `type` (one of `article`, `book`, `documentation`, `repository`, `curated-list`, `discussion`), `authors` (list of strings, may be empty), `tags` (list of strings), `url` (string).

#### Scenario: Curated list of talks classified as resource
- **WHEN** a bookmark points to another curated collection (e.g. `s16h/py-must-watch`)
- **THEN** it appears in `resources.yaml` with `type: curated-list`, not in `talks.yaml`

#### Scenario: Online book chapter
- **WHEN** a bookmark points to "Python 3 Patterns, Recipes and Idioms" on Read the Docs
- **THEN** it appears in `resources.yaml` with `type: book`

### Requirement: Exclusions dataset schema
`data/excluded.yaml` SHALL be a YAML list. Each entry SHALL have exactly these keys: `url` (the original bookmark's canonical URL), `reason` (a non-empty string), and `replaced_by` (null, or a URL that appears as a `url` or alternative URL in `talks.yaml` or `resources.yaml`).

#### Scenario: Non-resource excluded
- **WHEN** the YouTube search-results bookmark is excluded
- **THEN** `excluded.yaml` has an entry with its canonical URL, a reason, and `replaced_by: null`

#### Scenario: Dead link replaced
- **WHEN** an old pyvideo.org URL is dead and the same recording is found at a new URL
- **THEN** `excluded.yaml` has an entry for the old URL whose `replaced_by` is a URL present in `talks.yaml`

#### Scenario: Dangling replacement rejected
- **WHEN** `replaced_by` names a URL that is in neither `talks.yaml` nor `resources.yaml`
- **THEN** validation fails and names the entry

### Requirement: Curation data covers every original bookmark
Every original bookmark's canonical URL SHALL appear in exactly one place: a talk's `url` or `alternative_urls`, a resource's `url`, or an `excluded.yaml` entry's `url`. Coverage SHALL be checkable from `book_marks.html` and `data/` alone.

#### Scenario: Full coverage
- **WHEN** the validator compares the canonical URLs of the 56 bookmarks against `data/`
- **THEN** every URL is covered once, and the check reports 56/56

#### Scenario: Missing bookmark detected
- **WHEN** a bookmark's canonical URL appears in none of the three files
- **THEN** validation fails and names the source index

### Requirement: Dataset validation is independent of reports
Dataset validation SHALL read only `book_marks.html` and `data/`. It SHALL pass or fail the same way whether or not `reports/` exists.

#### Scenario: Validate without reports
- **WHEN** `reports/` is absent and validation runs
- **THEN** validation completes with the same result as when `reports/` is present

### Requirement: Metadata only from public evidence
Each non-null metadata value SHALL come from a public source (platform page, oEmbed, conference schedule, pyvideo.org). Values SHALL NOT be guessed. When no source is found, the value SHALL be `null`, or an empty list for list fields.

#### Scenario: Duration unavailable
- **WHEN** no public source gives a talk's length
- **THEN** `duration_seconds` is `null`

#### Scenario: Ambiguous bookmark title
- **WHEN** a bookmark's only title is "Keynote" and the public page does not identify the speaker or event
- **THEN** the unknown fields stay `null`, and the talk is flagged for manual review

### Requirement: Year means event year
`year` SHALL be the year the talk was presented. A video upload or publication year SHALL NOT fill `year` unless a source confirms the talk was presented that year.

#### Scenario: Upload year differs from conference year
- **WHEN** a talk was presented at PyCon 2012 but uploaded in 2014
- **THEN** `year` is 2012

#### Scenario: Only upload year known
- **WHEN** only the upload date is known and no event year can be confirmed
- **THEN** `year` is `null`, and the report notes the upload year as a lead

### Requirement: Primary URL preference
A talk's `url` SHALL be the most authoritative recording that is not known to be unavailable. Preference order: (1) official conference or organiser channel, (2) pyvideo.org or archive.org mirror of the official recording, (3) speaker or other legitimate upload. All other legitimate copies SHALL be kept in `alternative_urls`.

#### Scenario: Official channel preferred over aggregator
- **WHEN** a talk exists on the official PyCon YouTube channel and on pyvideo.org
- **THEN** the YouTube URL is `url`, and the pyvideo URL is in `alternative_urls`

### Requirement: Controlled taxonomy
Each talk SHALL have exactly one `category`, drawn from: Python Fundamentals and Idioms, Python Internals, Advanced Python, Software Design and Architecture, Concurrency and Parallelism, Performance Engineering, Testing and Code Quality, Web Development, Data Engineering and Data Science, Packaging and Deployment, Engineering Practices, Keynotes. A category with no talks SHALL NOT be used. The report SHALL show the count for each category.

#### Scenario: Topic beats format
- **WHEN** a keynote is mainly about one technical topic covered by another category
- **THEN** it is placed in that topic category with a `keynote` tag, and `Keynotes` is used only for general or cross-cutting keynotes

#### Scenario: Category outside the list rejected
- **WHEN** validation finds a category not in the allowed list
- **THEN** validation fails and names the offending entry

### Requirement: Tag conventions
Tags SHALL be lowercase kebab-case strings, unique within an entry, and SHALL describe the topic rather than repeat the category.

#### Scenario: Well-formed tags
- **WHEN** a talk on class decorators is tagged
- **THEN** its tags look like `decorators`, `metaprogramming`, not `Decorators` or `advanced-python`

### Requirement: Dataset scope limited to original bookmarks
Every entry in `talks.yaml` and `resources.yaml` SHALL trace back to at least one original bookmark, either directly or through an `excluded.yaml` replacement. Talks not in the original export SHALL NOT be added. A replacement recording of a bookmarked talk is allowed.

#### Scenario: Traceability
- **WHEN** the validator maps dataset entries to the canonical URLs of the original bookmarks, following `replaced_by` links
- **THEN** every dataset entry maps to one or more source indices

### Requirement: Datasets are valid and internally consistent
All three files SHALL parse as YAML and match their schemas. No URL SHALL appear more than once across `talks.yaml` and `resources.yaml`, counting `url` and `alternative_urls`, or more than once as a `url` in `excluded.yaml`. Every URL SHALL be absolute `https`/`http`. Talks and resources SHALL be sorted by category, then title. Exclusions SHALL be sorted by URL.

#### Scenario: Duplicate URL detected
- **WHEN** the same canonical URL appears in two entries
- **THEN** the consistency check fails and names both entries

#### Scenario: Clean run
- **WHEN** the consistency check runs on the final datasets
- **THEN** it reports zero errors
