# readme-generation Specification

## Purpose

Generates the public README from the curated YAML dataset, the single source of truth. Generation is deterministic and offline, and a check mode catches a stale committed README.

## Requirements

### Requirement: Generate README from the curated dataset
`uv run python scripts/build_readme.py` SHALL write `README.md` from `data/talks.yaml` and `data/resources.yaml`. It SHALL NOT read `archive/` or `reports/` and SHALL NOT use the network. Before rendering, it SHALL run the same schema and consistency validation as `scripts/validate_data.py`, and SHALL refuse to write output if that validation fails.

#### Scenario: Offline generation
- **WHEN** the generator runs with no network access and with `archive/` and `reports/` absent
- **THEN** it writes `README.md` successfully

#### Scenario: Invalid data blocks generation
- **WHEN** two talks share a URL
- **THEN** the generator exits non-zero, names the duplicate, and leaves `README.md` unchanged

### Requirement: Deterministic output
The same input data SHALL always produce byte-identical output. The output SHALL contain no timestamps, no run-specific values and no locale-dependent formatting. It SHALL use LF line endings and end with exactly one newline.

#### Scenario: Idempotent regeneration
- **WHEN** the generator runs twice in a row
- **THEN** the second run produces the same bytes as the first

### Requirement: Check mode for outdated README
`scripts/build_readme.py --check` SHALL compare the README it would generate with the committed `README.md` without writing anything. It SHALL exit 0 when they are identical. Otherwise it SHALL exit non-zero with a message naming the regeneration command.

#### Scenario: Up to date
- **WHEN** `README.md` was just generated and `--check` runs
- **THEN** it exits 0 and does not modify the file

#### Scenario: Outdated
- **WHEN** `data/talks.yaml` changed after `README.md` was generated
- **THEN** `--check` exits non-zero and leaves `README.md` unchanged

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

### Requirement: Contents with working anchors
`## Contents` SHALL link to every rendered category section with its talk count, followed by the remaining rendered sections. Each link target SHALL equal the anchor GitHub generates for that heading: lowercase, punctuation other than hyphens and spaces removed, spaces replaced by hyphens.

#### Scenario: Anchor for a multi-word heading
- **WHEN** the heading `## Data Engineering and Data Science` is rendered
- **THEN** the contents entry links to `#data-engineering-and-data-science` and shows the number of talks in that category

### Requirement: Dynamic collection statistics
The statistics line SHALL be computed from the data. It SHALL state the number of talks, the number of populated categories, the earliest and latest known presentation years (omitted when no year is known), and the number of additional resources. No count SHALL be hardcoded.

#### Scenario: Statistics follow the data
- **WHEN** a talk from 2019 is added to a dataset whose latest year was 2017
- **THEN** the talk count goes up by one and the latest year becomes 2019, with no code change

### Requirement: Talk tables
Each category SHALL render as one Markdown table with the columns `Talk | Speaker | Event | Year | Duration`.
- The Talk cell SHALL be the title linked to the primary `url`.
- Raw URLs, tags, validation data and platform names for primary links SHALL NOT be shown.
- Rows SHALL be sorted by year descending, then by title case-insensitively. Rows with unknown years come last.

#### Scenario: Sorting with unknown year
- **WHEN** a category has talks from 2017 and 2012 and one with `year: null`
- **THEN** the rows appear in the order 2017, 2012, then the unknown-year talk

#### Scenario: Title linked to primary URL
- **WHEN** a talk is rendered
- **THEN** its title is a Markdown link to its `url`, and no bare URL text appears in the row

### Requirement: Cell formatting
- Multiple speakers SHALL be joined with ", ".
- Durations SHALL render as `MM:SS` under one hour and `H:MM:SS` from one hour up.
- Unknown values (null, or an empty speaker list) SHALL render as an em dash `—`.

#### Scenario: Duration formats
- **WHEN** durations of 1538, 330 and 10913 seconds are rendered
- **THEN** they show as `25:38`, `05:30` and `3:01:53`

#### Scenario: Multiple and unknown speakers
- **WHEN** a talk has speakers `["Augie Fackler", "Nathaniel Manista"]` and another has `[]`
- **THEN** the cells read `Augie Fackler, Nathaniel Manista` and `—`

### Requirement: Markdown safety
Text from the dataset SHALL be escaped so it cannot break table structure, links or formatting:
- In table cells and link text: `\`, `|`, `*`, `_`, `` ` ``, `[`, `]`, `<`, `>`.
- In link targets: spaces, `(` and `)` SHALL be percent-encoded.

#### Scenario: Pipe in a title
- **WHEN** a title contains `|`
- **THEN** the rendered table row still has exactly five cells

#### Scenario: Brackets and parentheses
- **WHEN** a title contains `[draft]` and its URL contains `(`
- **THEN** the link renders as one link with the brackets visible and the URL intact

### Requirement: Useful alternative recordings only
An alternative URL SHALL be shown next to the title, labelled with its platform, only when it is a recording on a different video platform from the primary (YouTube, Vimeo or Internet Archive). Index pages such as pyvideo.org SHALL NOT be shown.

#### Scenario: Archive.org primary with YouTube alternative
- **WHEN** a talk's primary URL is on archive.org and an alternative is a YouTube video
- **THEN** the Talk cell shows the title link followed by a `YouTube` link

#### Scenario: pyvideo index page hidden
- **WHEN** a talk's only alternative is a pyvideo.org page
- **THEN** no alternative link is rendered

### Requirement: Supplementary resources kept separate
Non-video resources SHALL be listed only after all talk sections.
- `## Additional Resources` SHALL have `### Books and Articles` (types book, article, documentation) and `### Other Resources` (types repository, discussion).
- `## Related Collections` SHALL list `curated-list` resources, with a note that they are independent projects not affiliated with this one.
- Each item SHALL be a title link, followed by its authors when known.

#### Scenario: Attribution kept
- **WHEN** a resource has authors `["David Beazley", "Brian Jones"]`
- **THEN** its bullet reads as the linked title followed by "by David Beazley, Brian Jones"

#### Scenario: No affiliation implied
- **WHEN** Related Collections is rendered
- **THEN** it states that the listed collections are independent and not affiliated with this repository

### Requirement: Fixed editorial sections
`## Origins` SHALL contain the owner-supplied paragraph about the 2017 Jupyter and BeautifulSoup experiment, with a relative link to `archive/2017/parse_video_links.ipynb`. `## Contributing` SHALL link to `CONTRIBUTING.md`. `## License` SHALL describe the licence scope set out in `project-licensing`.

#### Scenario: Origins link resolves
- **WHEN** the README is rendered on GitHub
- **THEN** the Origins link opens the archived notebook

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

### Requirement: CI status badge
Directly below the title, the README SHALL show one CI status badge. The badge SHALL show the status of the `CI` workflow (`.github/workflows/ci.yml`) on the default branch, and SHALL link to that workflow's GitHub Actions page in this repository. The repository, workflow file and branch SHALL be fixed in the generator, not detected at run time, so output stays deterministic.

#### Scenario: Badge placement and target
- **WHEN** the README is generated
- **THEN** the paragraph after the title is the CI badge image for `ci.yml` on `master`, wrapped in a link to that workflow's GitHub Actions page
