# project-licensing Specification

## Purpose

Defines what this repository licenses and under which terms: MIT for code, CC BY 4.0 for curation and documentation. It also makes clear that third-party content is not covered by either licence.

## Requirements

### Requirement: MIT licence for code
`LICENSE` SHALL contain the standard, unmodified MIT licence text. Its copyright line SHALL name the repository owner. It SHALL apply to the original Python scripts, tooling and tests.

#### Scenario: Standard text
- **WHEN** `LICENSE` is compared with the SPDX `MIT` template
- **THEN** it differs only in the copyright year and holder line

### Requirement: CC BY 4.0 for curation and documentation
`LICENSE-CC-BY-4.0` SHALL contain the standard, unmodified Creative Commons Attribution 4.0 International legal code. It SHALL apply to the original curation in `data/`, meaning the selection, arrangement, categorisation, tags and original text, and to the original documentation.

#### Scenario: Standard legal code
- **WHEN** `LICENSE-CC-BY-4.0` is compared with the official `legalcode.txt` from creativecommons.org
- **THEN** the text is identical

### Requirement: Licence scope documented and third-party content excluded
The README's `## License` section SHALL state which paths each licence covers. It SHALL also state that the linked videos, articles, books, repositories and other resources belong to their respective copyright holders and are not covered by either licence. It SHALL NOT claim rights over third-party content or factual metadata beyond rights actually held. Existing third-party attribution and licences SHALL be preserved.

#### Scenario: Scope stated
- **WHEN** a reader opens the README License section
- **THEN** it maps scripts and tests to MIT, data and documentation to CC BY 4.0, and third-party resources to their owners

#### Scenario: No ownership overreach
- **WHEN** the licence text and README are reviewed
- **THEN** neither claims ownership of talk recordings, titles, speaker names or linked works
