# Spec Delta

## MODIFIED Requirements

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
