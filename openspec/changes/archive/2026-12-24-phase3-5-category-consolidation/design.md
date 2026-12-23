# Design

## Context

- **Category list:** `CATEGORIES` in `scripts/validate_data.py` holds 12 names. It is used for validation, for README section order and in tests. 7 of the 12 have talks.
- **YAML sort rule:** `talks.yaml` is sorted by `(category, title.casefold())`, and validation enforces that order. Renaming categories therefore reorders entries in the file.
- **Anchors:** `github_anchor` in `build_readme.py` only handles ASCII. It keeps `[a-z0-9 _-]` and replaces spaces.
- **Emoji test:** `test_fixed_sections_and_restraint` asserts that the README has no emoji.
- **Report tool:** `phase1_report.py`, the historical Phase 1 report tool, imports `CATEGORIES` and mentions `Keynotes` in one diagnostic line.

## Goals / Non-Goals

**Goals:**
- Apply the brief's renames and moves exactly.
- Keep the README deterministic.
- Make anchors correct on GitHub.
- Keep the tests independent of collection size.

**Non-Goals:**
- A talk-format field.
- Moving any talk other than the six named.
- Re-tagging.
- Changing archived OpenSpec changes or `archive/`.

## Decisions

**D1. Single source of order.**
- `CATEGORIES` becomes the seven new names, in the required order. Validation and README order both come from it.
- The YAML keeps its existing alphabetical-by-category sort. That rule is about stable diffs, not display order, so it doesn't change.
- **Rejected:** sorting the YAML by taxonomy order. It would mean new sort-key code for no reader benefit.

**D2. Emojis live only in the generator.**
- `build_readme.py` gets `CATEGORY_EMOJI: dict[str, str]`, keyed by the category names in `CATEGORIES`, and a helper `category_heading(c) -> f"{emoji} {c}"`. It is used for the `##` heading and the Contents link text.
- A test asserts that `set(CATEGORY_EMOJI) == set(CATEGORIES)`, so adding a category without an emoji fails.
- `🏗️` is stored as `U+1F3D7 U+FE0F`, exactly as given in the brief.

**D3. GitHub anchor algorithm.**
- `github_anchor` reproduces GitHub's heading slugger:
  1. lowercase the heading
  2. remove every character that is not a Unicode word character, a hyphen or a space (Python `re.sub(r"[^\w\- ]", "", s)`)
  3. replace each space with `-`
- Emojis, U+FE0F and `&` are dropped, and spaces are kept, so the results are:
  - `🐍 Python Language & Idioms` → `-python-language--idioms`
  - `🏗️ Software Design & Architecture` → `-software-design--architecture`
- The current headings are ASCII, and their anchors are unchanged. The Unicode `\w` also matches GitHub for non-ASCII letters (for example `Æ`).
- Tests pin the anchor for every category heading, plus the ASCII section headings.
- **Remote check:** after merge, click each Contents link on github.com, because the slug rules are GitHub's.

**D4. Data migration** is a one-time script kept in a scratch directory and not committed:
- Map each category through the rename table, then apply the six title-keyed moves.
- Re-sort by the existing key and dump with the same YAML style as the current file. Before rewriting anything, confirm that a dump of the unchanged data reproduces the current file byte for byte.
- Verify that every non-category field is unchanged for all 37 talks, matched by URL. Check the distribution against the brief's acceptance counts (12/5/6/4/3/5/2, total 37) in the migration output only.

**D5. Tests.**
- Fixtures move to the new names:
  - Keynotes → Python in Production in the order tests
  - Web Development → Testing & Code Quality
  - Python in Production replaces Python Internals as the "empty category" example
- The "no emoji" assertion becomes "every emoji is on a category heading or Contents line".
- New tests cover heading text, the anchors for all seven headings, and every category having an emoji.
- A dataset test checks that no talk uses a removed category. This is already covered by the allowed-list validation, so it is only an assertion in `test_validate`.
- No test hard-codes per-category counts.

**D6. Empty categories are not enforced by validation** (spec: Taxonomy growth). The README already omits empty categories. Making validation fail on an empty allowed category would break small test fixtures and would block a PR that removes a category's last talk until the taxonomy is edited too. The principle is documented in the spec and CONTRIBUTING.md instead.

**D7. `phase1_report.py` is left unchanged.** It imports the new tuple and still runs. Its "keynote classified by topic" diagnostic now lists every keynote, which is accurate under the new principles. The tool is historical, so it is not changed.

**D8. CONTRIBUTING.md.**
- Replace the category sentence with the seven names (no emojis) and a short "Choosing a category" list of the principles.
- Include one example: a keynote about testing goes under Testing & Code Quality with a `keynote` tag, and its title stays as published.

**D9. Banner processing** is done once, with macOS `sips` and a stdlib-only re-encoder in a scratch directory. No project tooling or dependency is involved.
- The clean dark artwork band is rows 92–632 of the 2170 × 725 original, giving 2170 × 541. Rows 90–91 and 633–634 are anti-aliased edges of the white bands.
- Trim 3 px of flat navy from each side, giving 2164 × 541, exactly 4:1. The nearest artwork is 100 px from the left edge and 68 px from the right.
- Scale uniformly by ×0.9464 to 2048 × 512, so there is no distortion.
- Re-encode losslessly with per-row adaptive filters and zlib level 9. Keep `gAMA`/`cHRM` and drop `eXIf`/`iTXt`, which hold only dimensions and colour space. The pixels are verified identical to the scaled image. The file is 806 KB, against 1.24 MB for the original.
- Tests assert that the committed file is a 2048 × 512 PNG, by reading the IHDR with the stdlib.

**D10. README head.** The output starts with:
```
<!-- generated note -->

# ![Awesome Python Talks](assets/banner.png "A speaker presenting the Python logo to a conference audience")

[![CI](…)](…)

<approved introduction>

<statistics line>
```
- The banner is the semantic H1. Its alt text, "Awesome Python Talks", is the heading's accessible text, so there is no duplicate visible title.
- The descriptive part of the approved alt text becomes the image's `title` attribute.
- **Verified with GitHub's Markdown API:** the result is `<h1><a href=…><img alt="Awesome Python Talks" title="…"></a></h1>`. The link around the image is GitHub's default for every image.
- **Cosmetic effect:** GitHub's styles draw a thin rule under an H1, so a faint line appears below the banner. This was accepted.
- `TITLE`/`DESCRIPTION` give way to `BANNER_PATH`, `BANNER_ALT`, `BANNER_TITLE` and `INTRODUCTION`. The introduction is the owner's text, joined into one paragraph.
- **Rejected:**
  - a separate text H1, because it duplicates the title in the banner
  - an HTML `<h1><img></h1>`, because Markdown syntax is simpler and GitHub renders the same element

**D11. Editorial text.**
- `INTRODUCTION` and `STORY` are fixed constants, verbatim from the owner, with line breaks inside paragraphs joined into single spaces.
- `STORY` keeps the owner's link text, "original Jupyter notebook", and its relative target.
- Tests assert both constants appear verbatim in the output.

**D12. Section headings.** Section headings come from one ordered list of `(name, icon or None)`:
- Additional Resources (📚)
- Related Collections (🔗)
- The Story Behind This Collection
- Contributing
- License

The Contents link text and anchors are generated from the full heading text, so icons and anchors can't drift apart.

**D13. Missing icon.**
- `category_heading(c)` returns `f"{emoji} {c}"` when an emoji is registered, and plain `c` otherwise. It never raises.
- Two tests cover this:
  - a registry test requiring `set(CATEGORY_EMOJI) == set(CATEGORIES)`
  - a robustness test that removes one emoji with monkeypatch, renders, and checks the plain heading and its anchor

**D14. Link check test.**
- Parse the committed README:
  - collect every heading and compute its GitHub anchor
  - assert that headings are unique and every `](#x)` target is among the anchors
  - assert that every relative `](path)` and image path exists from the repository root
- Fixtures cover anchors for each of the 7 category headings and the 2 iconified section headings, including the U+FE0F, `&` and double-hyphen cases.

## Risks / Trade-offs

- **GitHub changes its slug rules** → The anchor tests pin today's behaviour. The post-merge click-through check is listed as remote verification.
- **Emojis render differently across platforms or in text-only views** → Category names remain plain text next to the emoji, and the YAML has none.
- **No H1 in the README** → Some tools use the first H1 as the title. GitHub shows the repository name, and the banner's alt text carries the title for screen readers.
- **The banner depicts the Python logo** → The owner chose to keep it. No text claims PSF affiliation or endorsement, and none will be added.
- **The banner adds about 0.8 MB to the repository** → This is a one-time cost. Further shrinking would mean lossy quantisation, which wasn't requested.
- **The YAML re-sort produces a large diff** → It is a pure reorder plus category edits. D4 checks this field by field, and the review can use `git diff --word-diff`.
- **Contributors with existing PRs using old names** → Validation names the invalid category. CONTRIBUTING.md lists the new ones.

## Migration Plan

Apply in one PR: code, data, README, docs and tests together, because validation rejects old names as soon as `CATEGORIES` changes. Roll back with `git revert`.
