# Spec Delta

## ADDED Requirements

### Requirement: CI status badge
Directly below the title, the README SHALL show one CI status badge. The badge SHALL show the status of the `CI` workflow (`.github/workflows/ci.yml`) on the default branch, and SHALL link to that workflow's GitHub Actions page in this repository. The repository, workflow file and branch SHALL be fixed in the generator, not detected at run time, so output stays deterministic.

#### Scenario: Badge placement and target
- **WHEN** the README is generated
- **THEN** the paragraph after the title is the CI badge image for `ci.yml` on `master`, wrapped in a link to that workflow's GitHub Actions page

## MODIFIED Requirements

### Requirement: README structure
The README SHALL contain, in this order:
1. The `# Awesome Python Talks` heading, the CI status badge and the fixed one-sentence description.
2. A statistics line.
3. `## Contents`.
4. One `##` section for each non-empty category, in the taxonomy order defined by `curated-dataset`.
5. `## Additional Resources`, `## Related Collections`, `## Origins`, `## Contributing` and `## License`.

Sections with no entries SHALL be omitted.

#### Scenario: Empty category omitted
- **WHEN** no talk has category `Python Internals`
- **THEN** the README has no `Python Internals` heading and no contents entry for it

#### Scenario: Category order
- **WHEN** talks exist in `Keynotes` and in `Python Fundamentals and Idioms`
- **THEN** the Fundamentals section appears before the Keynotes section

### Requirement: Restrained presentation
The README SHALL NOT contain:
- emojis or decorative banners
- any badge other than the single CI status badge
- popularity indicators, ratings, rankings or endorsements
- generated text claiming personal experience
- generation timestamps

It SHALL NOT render URLs listed in `data/excluded.yaml`.

#### Scenario: Excluded resources absent
- **WHEN** the README is generated
- **THEN** none of the URLs in `data/excluded.yaml` appear in it

#### Scenario: Exactly one badge
- **WHEN** the README is generated
- **THEN** it contains exactly one image link, the CI status badge, and no third-party badge services
