## MODIFIED Requirements

### Requirement: CI status badge
Directly below the banner, the README SHALL show one CI status badge. The badge SHALL show the status of the `CI` workflow (`.github/workflows/ci.yml`) on the default branch, and SHALL link to that workflow's GitHub Actions page in this repository. The repository, workflow file and branch SHALL be fixed in the generator, not detected at run time, so output stays deterministic.

#### Scenario: Badge placement and target
- **WHEN** the README is generated
- **THEN** the paragraph after the banner is the CI badge image for `ci.yml` on `main`, wrapped in a link to that workflow's GitHub Actions page
