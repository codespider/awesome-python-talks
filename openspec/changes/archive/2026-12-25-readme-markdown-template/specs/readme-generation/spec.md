## MODIFIED Requirements

### Requirement: Generate README from the curated dataset
`uv run python scripts/build_readme.py` SHALL write `README.md` from `data/talks.yaml`, `data/resources.yaml` and the README template `templates/README.template.md`. It SHALL NOT read `archive/` or `reports/` and SHALL NOT use the network. Before rendering, it SHALL run the same schema and consistency validation as `scripts/validate_data.py`, and SHALL refuse to write output if that validation fails.

#### Scenario: Offline generation
- **WHEN** the generator runs with no network access and with `archive/` and `reports/` absent
- **THEN** it writes `README.md` successfully

#### Scenario: Invalid data blocks generation
- **WHEN** two talks share a URL
- **THEN** the generator exits non-zero, names the duplicate, and leaves `README.md` unchanged

#### Scenario: Template edit makes README stale
- **WHEN** a sentence in `templates/README.template.md` changes and `README.md` is not regenerated
- **THEN** `scripts/build_readme.py --check` exits non-zero

### Requirement: CI status badge
Directly below the banner, the README SHALL show one CI status badge. The badge SHALL show the status of the `CI` workflow (`.github/workflows/ci.yml`) on the default branch, and SHALL link to that workflow's GitHub Actions page in this repository. The repository, workflow file and branch SHALL be fixed in the README template, not detected at run time, so output stays deterministic.

#### Scenario: Badge placement and target
- **WHEN** the README is generated
- **THEN** the paragraph after the banner is the CI badge image for `ci.yml` on `main`, wrapped in a link to that workflow's GitHub Actions page

### Requirement: Owner-supplied editorial content
The README MAY contain first-person statements only in editorial text that the repository owner has explicitly supplied and approved: the introduction paragraph and The Story Behind This Collection. That text SHALL be reproduced verbatim from the README template. Generated or inferred personal experiences, testimonials, endorsements and opinions SHALL NOT appear anywhere.

#### Scenario: Approved introduction reproduced verbatim
- **WHEN** the README is generated
- **THEN** the paragraph after the CI badge is exactly the approved introduction, followed directly by the generated statistics line

#### Scenario: No invented personal content
- **WHEN** talk or resource entries are rendered
- **THEN** their rows contain only dataset values and contain no first-person commentary

## ADDED Requirements

### Requirement: README template
The README's fixed text and section order SHALL live in `templates/README.template.md`. The generator SHALL fill it with the standard library's `string.Template.substitute()`. The data-driven blocks SHALL each have exactly one placeholder: `$stats`, `$contents`, `$categories`, `$resources` and `$collections`. Generation SHALL fail if a placeholder is unknown, missing or malformed.

#### Scenario: Placeholders used exactly once
- **WHEN** the test suite runs
- **THEN** the template contains each of the five placeholders exactly once and no other `$` placeholder

#### Scenario: Unknown placeholder fails
- **WHEN** the template contains `$unknown`
- **THEN** the generator exits non-zero and leaves `README.md` unchanged

### Requirement: Generated blocks fit the template
Dataset text containing `$` SHALL be output literally. A section with no entries SHALL render as an empty block and SHALL NOT leave extra blank lines. The Contents list SHALL be derived from the rendered `##` headings.

#### Scenario: Dollar sign in data
- **WHEN** a talk title contains `$5`
- **THEN** the generated README shows `$5` in that talk's row and generation succeeds

#### Scenario: Empty optional section
- **WHEN** there are no supplementary resources
- **THEN** the README has no Additional Resources or Related Collections section, and never two consecutive blank lines

#### Scenario: Renamed fixed section
- **WHEN** the template's `## Contributing` heading is renamed
- **THEN** the regenerated Contents links to the new heading's anchor without any change to Python code
