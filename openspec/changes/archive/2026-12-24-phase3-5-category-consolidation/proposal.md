# Proposal

## Why

The 12-category taxonomy from Phase 1 mixes subject matter with presentation format, and it has three near-empty, overlapping buckets:
- `Keynotes` is a format.
- `Engineering Practices` is a catch-all.
- `Web Development` holds a single talk.

Five of the 12 categories have no talks at all. Consolidating to seven subject-based categories makes the README easier to scan and gives contributors a clear rule for where a talk belongs.

## What Changes

- **New taxonomy.** Replace the 12 allowed categories with these 7, in this order:
  1. Python Language & Idioms
  2. Advanced Python
  3. Software Design & Architecture
  4. Testing & Code Quality
  5. Data Science & Databases
  6. Packaging & Deployment
  7. Python in Production
- **Renames:**
  - Python Fundamentals and Idioms → Python Language & Idioms
  - Software Design and Architecture → Software Design & Architecture
  - Testing and Code Quality → Testing & Code Quality
  - Data Engineering and Data Science → Data Science & Databases
  - Packaging and Deployment → Packaging & Deployment
- **Moves:**
  - "What Makes Python Awesome" → Python Language & Idioms
  - "Deleting Code Is Hard And You Should Do It" and "How To Shut Down Tolkien" → Testing & Code Quality
  - "Secrets of a WSGI master." → Packaging & Deployment
  - "Spotify and Python: love at first sight" and "OpenERP: 100% pythonic way for business management" → Python in Production
- **Removed categories:**
  - Keynotes, Web Development and Engineering Practices.
  - The never-used Python Internals, Concurrency and Parallelism, and Performance Engineering.
- **`data/talks.yaml`:** only `category` values change, plus the re-sorting that follows from the new names. Titles (including "Keynote: …"), URLs, speakers, events, years, durations and tags are unchanged, and `keynote` tags are kept. `resources.yaml` and `excluded.yaml` are unchanged.
- **README:**
  - Category headings and their Contents entries get a fixed emoji per category, added by the generator. The YAML never contains emojis.
  - Contents anchors follow GitHub's slug rules for headings with emojis and `&`.
- **Classification principles** are written into the `curated-dataset` spec and `CONTRIBUTING.md`:
  - categories are subjects, and formats are tags
  - exactly one category per talk, with no duplicates across categories
  - no catch-alls
  - classify by primary subject
  - add a category only when the content justifies it, and never leave one empty
- **README presentation:**
  - The owner-supplied banner (`assets/banner.png`, cropped from 2170 × 725 to 2048 × 512, with the white bands removed and no stretching) replaces the visible title.
  - The CI badge stays directly below the banner.
  - The owner-supplied first-person introduction replaces the one-sentence description, with the generated statistics directly below it.
  - "The Story Behind This Collection" (owner-supplied) replaces Origins and keeps the notebook link.
  - 📚 and 🔗 icons are added to Additional Resources and Related Collections.
- **Editorial rule:** the README spec separates owner-supplied, approved editorial content, which may be in the first person, from generated or inferred personal experiences, testimonials or endorsements, which remain prohibited.
- **Navigation:**
  - Anchors follow GitHub's heading rules, including emojis, variation selectors, `&` and consecutive hyphens.
  - A test checks every in-page and relative link in the README.
- **Extensibility:** tests require every registered category to have an icon, and the generator still renders a plain heading if one is missing.
- **Not included:**
  - a talk-format field
  - new dependencies
  - new talks or resources
  - changes to historical artefacts or archived OpenSpec changes

## Capabilities

### New Capabilities
- None.

### Modified Capabilities
- `curated-dataset`:
  - Controlled taxonomy: the new list, order and classification principles.
  - Tag conventions: presentation formats are expressed as tags.
- `readme-generation`:
  - The banner replaces the title, with the CI badge below it.
  - Owner-supplied introduction and story, and the editorial-content rule.
  - Section icons.
  - Internal link checks.
  - Graceful handling of a missing icon.
  - Category headings carry generator-applied emojis.
  - Contents anchors handle emojis and `&`.
  - Restrained presentation allows only the category emojis and the two section icons (headings and Contents), and only the banner and CI badge as images.
  - The README structure scenarios use the new category names.
- `contribution-guidelines`: CONTRIBUTING.md documents the categories and classification principles.

## Impact

- **Code:**
  - `scripts/validate_data.py`: the `CATEGORIES` tuple.
  - `scripts/build_readme.py`: the emoji map, heading rendering and GitHub anchor function.
- **Data:** `data/talks.yaml`, with 37 entries: 31 renamed and 6 reassigned. The YAML is re-sorted by its existing rule.
- **Tests:** `tests/test_build_readme.py` and `tests/test_validate.py` replace old category names in fixtures and add tests for emoji headings and anchors. No category counts are hard-coded.
- **Docs:** `README.md` (regenerated) and `CONTRIBUTING.md`.
- **Asset:** `assets/banner.png`, which is new to the repository. It is processed losslessly after a single resample, and its metadata chunks (EXIF/XMP: dimensions and colour space only) are dropped.
- **Historical:** `scripts/phase1_report.py` still works with the new tuple and is left unchanged.
- **Migration acceptance check (one time, not in tests):** 12 / 5 / 6 / 4 / 3 / 5 / 2 talks across the seven categories in order, 37 in total.
