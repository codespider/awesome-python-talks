# Spec Delta

## ADDED Requirements

### Requirement: Banner
The README's only H1 SHALL be the owner-supplied banner image `assets/banner.png`, a 2048 × 512 PNG referenced by a relative path. The image's alt text, "Awesome Python Talks", is the heading's accessible text. Its title SHALL be "A speaker presenting the Python logo to a conference audience". There SHALL be no separate visible title text. No text SHALL state or imply affiliation with or endorsement by the Python Software Foundation.

#### Scenario: Banner is the H1
- **WHEN** the README is generated
- **THEN** its first content line, after the generated-file comment, is `# ![Awesome Python Talks](assets/banner.png "A speaker presenting the Python logo to a conference audience")`, and no other line is an H1

#### Scenario: Banner file present
- **WHEN** the test suite runs
- **THEN** `assets/banner.png` exists and is a 2048 × 512 PNG

### Requirement: Owner-supplied editorial content
The README MAY contain first-person statements only in editorial text that the repository owner has explicitly supplied and approved: the introduction paragraph and The Story Behind This Collection. That text SHALL be reproduced verbatim from fixed strings in the generator. Generated or inferred personal experiences, testimonials, endorsements and opinions SHALL NOT appear anywhere.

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

## MODIFIED Requirements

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

### Requirement: Fixed editorial sections
`## The Story Behind This Collection` SHALL contain the owner-supplied narrative verbatim, including its relative link to `archive/2017/parse_video_links.ipynb`. It replaces `## Origins`. `## Contributing` SHALL link to `CONTRIBUTING.md`. `## License` SHALL describe the licence scope set out in `project-licensing`.

#### Scenario: Origins link resolves
- **WHEN** the README is rendered on GitHub
- **THEN** the "original Jupyter notebook" link in The Story Behind This Collection opens the archived notebook, and there is no `## Origins` heading

### Requirement: CI status badge
Directly below the banner, the README SHALL show one CI status badge. The badge SHALL show the status of the `CI` workflow (`.github/workflows/ci.yml`) on the default branch, and SHALL link to that workflow's GitHub Actions page in this repository. The repository, workflow file and branch SHALL be fixed in the generator, not detected at run time, so output stays deterministic.

#### Scenario: Badge placement and target
- **WHEN** the README is generated
- **THEN** the paragraph after the banner is the CI badge image for `ci.yml` on `master`, wrapped in a link to that workflow's GitHub Actions page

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
