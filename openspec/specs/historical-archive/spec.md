# historical-archive Specification

## Purpose

Keeps the 2017 bookmark-extraction experiment available as history: personal data is removed, the files sit in an archive directory, and nothing in day-to-day development depends on them.

## Requirements

### Requirement: Historical artefacts live in archive/2017
`book_marks.html`, `extracted_links.html` and `parse_video_links.ipynb` SHALL be located in `archive/2017/`. They SHALL be moved in a way git records as renames. Git history SHALL NOT be rewritten.

#### Scenario: Files relocated
- **WHEN** the repository root is listed
- **THEN** the three files are absent from the root and present in `archive/2017/`

#### Scenario: History preserved
- **WHEN** `git log --follow archive/2017/parse_video_links.ipynb` runs after the move is committed
- **THEN** it shows the 2017 commits

### Requirement: Archived bookmark exports are sanitised
Both archived HTML files SHALL be free of:
- personal YouTube playlist identifiers (`list=LL…`)
- tracking parameters (`imm_mid`, `cmp`, `utm_*`)
- bookmark creation timestamps (`ADD_DATE`)
- embedded favicon data (`ICON`)

Every other part of each anchor SHALL be preserved: the anchor count, document order, title text and destination URL.

#### Scenario: No personal metadata
- **WHEN** the archived HTML files are searched for `list=LL`, `ADD_DATE`, `ICON=`, `imm_mid` and `cmp=`
- **THEN** there are no matches

#### Scenario: Content preserved
- **WHEN** the sanitised export is parsed
- **THEN** it has 56 anchors with the same titles as before, and every href canonicalises to the same URL as before

### Requirement: Notebook preserved and runnable in place
The notebook's code cells SHALL keep their original source. Run from `archive/2017/` with BeautifulSoup available, the notebook SHALL read `book_marks.html` and regenerate an `extracted_links.html` with the same anchors, URLs and titles as the archived one.

#### Scenario: Run from the archive directory
- **WHEN** the notebook is executed with `archive/2017/` as its working directory
- **THEN** it completes without error, and its output lists the same 56 links in the same order

#### Scenario: Original code unchanged
- **WHEN** the code cells are compared with the pre-move notebook
- **THEN** their source is identical

### Requirement: Archive is documented
`archive/2017/README.md` SHALL briefly explain:
- what the files are and when they were made
- what was removed during sanitisation, including the fact that the unsanitised originals remain in git history
- how to run the notebook
- that nothing else in the repository depends on these files

#### Scenario: Purpose explained
- **WHEN** a reader opens `archive/2017/README.md`
- **THEN** it identifies the three files, the sanitisation applied, and the notebook run command

### Requirement: Normal workflows do not depend on the archive
README generation, default dataset validation and the unit tests that do not concern reconciliation SHALL succeed when `archive/` is absent. Tests that need the archive SHALL be skipped, not failed, when it is missing.

#### Scenario: Archive removed
- **WHEN** `archive/` is temporarily moved away
- **THEN** README generation and default validation succeed, and archive-dependent tests are reported as skipped
