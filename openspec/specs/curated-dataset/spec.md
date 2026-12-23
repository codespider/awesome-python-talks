# curated-dataset Specification

## Purpose

Defines the permanent, human-editable dataset of curated Python talks, non-video resources and exclusion decisions. This dataset is the single source for generating the README in later phases, and it records every curation decision.

## Requirements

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
Each talk SHALL have exactly one `category`, drawn from this list, in this order:
1. Python Language & Idioms
2. Advanced Python
3. Software Design & Architecture
4. Testing & Code Quality
5. Data Science & Databases
6. Packaging & Deployment
7. Python in Production

Category values in the YAML SHALL be plain text with no emojis. A category with no talks SHALL NOT be used. The report SHALL show the count for each category.

#### Scenario: Topic beats format
- **WHEN** a keynote is mainly about one technical topic
- **THEN** it is placed in that topic's category with a `keynote` tag. There is no format category.

#### Scenario: Category outside the list rejected
- **WHEN** validation finds a category not in the allowed list, such as `Keynotes`
- **THEN** validation fails and names the offending entry

### Requirement: Tag conventions
Tags SHALL be lowercase kebab-case strings, unique within an entry. They SHALL describe the topic rather than repeat the category. Presentation formats SHALL be expressed only as tags, for example `keynote`, `tutorial`, `workshop`, `webinar`, `lightning-talk` and `meetup`, never as a category or a separate field.

#### Scenario: Well-formed tags
- **WHEN** a talk on class decorators is tagged
- **THEN** its tags look like `decorators`, `metaprogramming`, not `Decorators` or `advanced-python`

#### Scenario: Format as a tag
- **WHEN** a talk is a tutorial session
- **THEN** it carries a `tutorial` tag and its category reflects its subject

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

### Requirement: Classification principles
Categories SHALL represent technical subject matter. Each talk SHALL have one primary category, chosen by its primary subject, and SHALL NOT be duplicated across categories. Multiple descriptive tags are allowed.

#### Scenario: No duplicate classification
- **WHEN** a talk fits two subjects
- **THEN** it appears once, under its primary subject, with tags for the secondary subject

### Requirement: Taxonomy growth
Generic catch-all categories SHALL NOT be created. A new category SHALL be introduced only when the collection's content justifies it, and SHALL NOT be left empty.

#### Scenario: Catch-all rejected
- **WHEN** a contributor proposes a category such as "Miscellaneous" or "Engineering Practices" for talks that fit existing subjects
- **THEN** the talks are classified under their subjects instead and no category is added

### Requirement: Titles preserved on reclassification
An official talk title SHALL NOT be changed because of classification, for example by removing "Keynote" from it.

#### Scenario: Keynote title preserved
- **WHEN** a talk titled "Keynote: Kubernetes for Pythonistas" is classified under Packaging & Deployment
- **THEN** its title still begins with "Keynote:" and it keeps its `keynote` tag
