# Tasks

## 1. Taxonomy and generator

- [x] 1.1 Replace `CATEGORIES` in `scripts/validate_data.py` with the seven new names, in the required order (D1). Verify: the tuple matches the spec list exactly, and none of the six removed names remain in `scripts/` apart from `phase1_report.py`'s historical diagnostic.
- [x] 1.2 In `scripts/build_readme.py`, add `CATEGORY_EMOJI` and `category_heading()`, and use them for category headings and Contents link text (D2). Make `github_anchor` follow GitHub's Unicode slug rules (D3). Verify: `github_anchor("🐍 Python Language & Idioms") == "-python-language--idioms"`, `github_anchor("🏗️ Software Design & Architecture") == "-software-design--architecture"`, and the anchors for all existing ASCII section headings are unchanged.

- [x] 1.3 Restructure the README head and sections (D10–D13):
  - banner, then the CI badge, then the verbatim `INTRODUCTION`, then the stats line
  - `STORY` replaces Origins
  - 📚/🔗 section icons
  - `category_heading()` handles a missing emoji without raising

  Verify: rendering a fixture gives that order, no H1, and no "Origins".

- [x] 1.4 Make the banner the semantic H1: `# ![Awesome Python Talks](assets/banner.png "<description>")` (D10). Verify: GitHub's Markdown API renders an `<h1>` whose image alt is "Awesome Python Talks", the README has exactly one H1, and the introduction is unchanged.

## 2. Data migration

- [x] 2.1 Write the one-time migration script in the scratch directory (D4). First confirm that dumping the current data reproduces `data/talks.yaml` byte for byte. Then apply the renames and the six moves, and re-sort.
- [x] 2.2 Verify the migrated data:
  - For all 37 talks, matched by URL, every field except `category` is identical: title, speakers, event, year, duration, tags, url and alternative_urls.
  - Exactly the six named titles changed category beyond the rename table.
  - The `keynote` tags are still present.
  - `resources.yaml` and `excluded.yaml` are unchanged.
  - The migration output shows 12/5/6/4/3/5/2, 37 in total, and this check exists only in the migration output.

- [x] 2.3 Install the processed banner at `assets/banner.png` (D9). Verify: it is a 2048 × 512 PNG, its pixels are identical to the scaled crop, it has no white edge rows or columns, and it is about 806 KB.

## 3. Tests

- [x] 3.1 Update `tests/test_build_readme.py` and `tests/test_validate.py` fixtures to the new names (D5). Replace the "no emoji" assertion with "emojis only on category heading or Contents lines".
- [x] 3.2 Add tests (D5):
  - every allowed category has an emoji
  - the heading format, `## 🧪 Testing & Code Quality`
  - every category's Contents link resolves to a rendered heading, using the new anchor function, with pinned expected anchors for two headings, one of them containing U+FE0F
  - removed categories such as `Keynotes` are rejected by validation

  - banner first with the approved alt text and no H1; the badge directly below; the verbatim introduction followed by the stats; the verbatim story, with its notebook link and no Origins
  - section icons on Additional Resources and Related Collections, and no emoji on Story, Contributing or License
  - a missing category emoji renders a plain heading with a resolving anchor and no crash
  - every in-page anchor and relative path in the committed README resolves (D14)
  - `assets/banner.png` is a 2048 × 512 PNG (stdlib IHDR read)

  Verify: pytest passes, and no test asserts per-category counts.

## 4. Documentation and README

- [x] 4.1 Update CONTRIBUTING.md with the seven categories and a short "Choosing a category" list of the classification principles, including the keynote example (D8). Verify: `test_contributing_example_entry_is_valid` passes, and the example entry uses a valid new category.
- [x] 4.2 Regenerate README.md. Verify:
  - `--check` passes, and two builds are byte-identical
  - seven category headings appear, in order, with emojis
  - the stats line reads "37 talks in 7 categories"
  - every Contents anchor matches a heading under the D3 algorithm
  - the full README is presented for review

## 5. Verification

- [x] 5.1 Run all CI gates exactly as written in `ci.yml` (lint, formatting, tests, dataset validation, README freshness, archive reconciliation), plus `uv sync --locked`, `openspec validate --all --strict` and actionlint on the unchanged workflow. Verify: all pass.
- [x] 5.2 Review the final diff. Verify:
  - `resources.yaml`, `excluded.yaml`, `archive/`, `uv.lock`, the workflow and the archived OpenSpec changes are unchanged
  - there are no new dependencies
  - no talk titles changed
  - the category distribution is presented for review

## Workflow follow-up

- Stop for owner review. Do not commit or push until approved.
- After merge, click each Contents link on github.com to confirm the anchors.
- Archive `phase3-5-category-consolidation` with spec sync.
