# readme-generation Specification

## Purpose

Generates the public README from the curated YAML dataset, the single source of truth. Generation is deterministic and offline, and a check mode catches a stale committed README.

## Requirements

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
1. The banner, the CI status badge, the approved introduction, and the statistics line directly after the introduction.
2. `## Contents`.
3. One `##` section for each non-empty category, in the taxonomy order defined by `curated-dataset`.
4. `## 📚 Additional Resources`, `## 🔗 Related Collections`, `## The Story Behind This Collection`, `## Contributing` and `## License`.

Sections with no entries SHALL be omitted.

#### Scenario: Empty category omitted
- **WHEN** no talk has category `Python in Production`
- **THEN** the README has no Python in Production heading and no contents entry for it

#### Scenario: Category order
- **WHEN** talks exist in `Python in Production` and in `Python Language & Idioms`
- **THEN** the Python Language & Idioms section appears before the Python in Production section

### Requirement: Contents with working anchors
`## Contents` SHALL link to every rendered category section with its talk count, followed by the remaining rendered sections. Each link target SHALL equal the anchor GitHub generates for that heading:
- the heading is lowercased
- emojis, variation selectors and punctuation other than hyphens and underscores are removed (`&` included)
- each space becomes a hyphen
- consecutive hyphens are kept, and leading hyphens are not trimmed

#### Scenario: Anchor for a multi-word heading
- **WHEN** the heading `## 📊 Data Science & Databases` is rendered
- **THEN** the contents entry links to `#-data-science--databases` and shows the number of talks in that category

#### Scenario: Emoji with variation selector
- **WHEN** the heading `## 🏗️ Software Design & Architecture` is rendered
- **THEN** the contents entry links to `#-software-design--architecture`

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
`## The Story Behind This Collection` SHALL contain the owner-supplied narrative verbatim, including its relative link to `archive/2017/parse_video_links.ipynb`. It replaces `## Origins`. `## Contributing` SHALL link to `CONTRIBUTING.md`. `## License` SHALL describe the licence scope set out in `project-licensing`.

#### Scenario: Origins link resolves
- **WHEN** the README is rendered on GitHub
- **THEN** the "original Jupyter notebook" link in The Story Behind This Collection opens the archived notebook, and there is no `## Origins` heading

### Requirement: Restrained presentation
The README SHALL NOT contain:
- emojis, except the fixed category emojis and the two section icons, on their headings and Contents entries
- banners or images other than the owner-supplied banner and the CI badge
- any badge other than the single CI status badge
- popularity indicators, ratings, rankings or endorsements
- personal statements outside the owner-supplied editorial content
- generation timestamps

It SHALL NOT render URLs listed in `data/excluded.yaml`.

#### Scenario: Excluded resources absent
- **WHEN** the README is generated
- **THEN** none of the URLs in `data/excluded.yaml` appear in it

#### Scenario: Exactly one badge
- **WHEN** the README is generated
- **THEN** it contains exactly two images, the banner followed by the CI status badge, and no third-party badge services

#### Scenario: Emojis confined to headings and contents
- **WHEN** the README is generated
- **THEN** every emoji in it appears on a heading line or a Contents entry

### Requirement: CI status badge
Directly below the banner, the README SHALL show one CI status badge. The badge SHALL show the status of the `CI` workflow (`.github/workflows/ci.yml`) on the default branch, and SHALL link to that workflow's GitHub Actions page in this repository. The repository, workflow file and branch SHALL be fixed in the README template, not detected at run time, so output stays deterministic.

#### Scenario: Badge placement and target
- **WHEN** the README is generated
- **THEN** the paragraph after the banner is the CI badge image for `ci.yml` on `main`, wrapped in a link to that workflow's GitHub Actions page

### Requirement: Banner
The README's only H1 SHALL be the owner-supplied banner image `assets/banner.png`, a 2048 × 512 PNG referenced by a relative path. The image's alt text, "Awesome Python Talks", is the heading's accessible text. Its title SHALL be "A speaker presenting the Python logo to a conference audience". There SHALL be no separate visible title text. No text SHALL state or imply affiliation with or endorsement by the Python Software Foundation.

#### Scenario: Banner is the H1
- **WHEN** the README is generated
- **THEN** its first content line, after the generated-file comment, is `# ![Awesome Python Talks](assets/banner.png "A speaker presenting the Python logo to a conference audience")`, and no other line is an H1

#### Scenario: Banner file present
- **WHEN** the test suite runs
- **THEN** `assets/banner.png` exists and is a 2048 × 512 PNG

### Requirement: Owner-supplied editorial content
The README MAY contain first-person statements only in editorial text that the repository owner has explicitly supplied and approved: the introduction paragraph and The Story Behind This Collection. That text SHALL be reproduced verbatim from the README template. Generated or inferred personal experiences, testimonials, endorsements and opinions SHALL NOT appear anywhere.

#### Scenario: Approved introduction reproduced verbatim
- **WHEN** the README is generated
- **THEN** the paragraph after the CI badge is exactly the approved introduction, followed directly by the generated statistics line

#### Scenario: No invented personal content
- **WHEN** talk or resource entries are rendered
- **THEN** their rows contain only dataset values and contain no first-person commentary

### Requirement: Category heading emojis
Each category heading SHALL be rendered as `## <emoji> <category>`, and the category's Contents entry SHALL use the same text. The emojis SHALL come only from the generator, never from the data files.

#### Scenario: Heading with emoji
- **WHEN** talks exist in Testing & Code Quality
- **THEN** the README has the heading `## 🧪 Testing & Code Quality`, while `data/talks.yaml` uses `category: Testing & Code Quality`

### Requirement: Category emoji mapping
The generator SHALL define exactly one fixed emoji for every allowed category:

| Category | Emoji |
|---|---|
| Python Language & Idioms | 🐍 |
| Advanced Python | ⚡ |
| Software Design & Architecture | 🏗️ |
| Testing & Code Quality | 🧪 |
| Data Science & Databases | 📊 |
| Packaging & Deployment | 📦 |
| Python in Production | 🏢 |

#### Scenario: Every category has an emoji
- **WHEN** a category is added to the allowed list without an emoji
- **THEN** the test suite fails

#### Scenario: Missing emoji does not crash generation
- **WHEN** the generator is given a category that has no emoji
- **THEN** it renders the plain heading `## <category>` with a matching Contents anchor, and does not raise an error

### Requirement: Section icons
The `## 📚 Additional Resources` and `## 🔗 Related Collections` headings, and their Contents entries, SHALL carry these fixed icons. The `Contents`, `The Story Behind This Collection`, `Contributing` and `License` headings SHALL NOT carry emojis.

#### Scenario: Section icons applied
- **WHEN** the dataset has books and curated lists
- **THEN** the README has `## 📚 Additional Resources` and `## 🔗 Related Collections`, and the Contents entries use the same text and resolve to them

### Requirement: Internal navigation links resolve
Every in-page link in the README (`](#…)`) SHALL resolve to a heading in the same README under GitHub's anchor rules. Every relative file link and image path SHALL point to a file that exists in the repository.

#### Scenario: All links checked
- **WHEN** the committed README is checked by the test suite
- **THEN** every `#anchor` matches exactly one rendered heading, and every relative path exists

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
