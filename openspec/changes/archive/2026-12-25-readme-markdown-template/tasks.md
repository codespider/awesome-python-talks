# Tasks

## 1. Specification

- [x] 1.1 Validate the change with `openspec validate readme-markdown-template --strict`

## 2. Template and renderer

- [x] 2.1 Create `templates/README.template.md` from the current README's fixed text: the generated-file comment, which now names the template, the banner, the badge, the introduction, `## Contents`, and the Story, Contributing and License sections. Add the five placeholders, each on its own line. Verify that `Template(text).is_valid()` is true
- [x] 2.2 Refactor `scripts/build_readme.py`:
  - add `TEMPLATE_PATH` and `render(talks, resources, template=None)`, with `substitute()` and blank-line collapsing
  - build Contents from the rendered headings using a sentinel
  - make `main()` fail cleanly on `KeyError` and `ValueError`
  - remove the prose, banner, badge and `STORY_HEADING` constants

  Verify that `uv run python scripts/build_readme.py` changes only line 1 of `README.md` (`git diff README.md`)
- [x] 2.3 Update `tests/test_build_readme.py`. Replace the references to the removed constants with literal verbatim text, checked against the rendered output. Add tests for:
  - each placeholder appearing exactly once, with no others
  - `$unknown` failing in `main()` with `README.md` untouched
  - a `$5` talk title rendering literally
  - no `\n\n\n` with and without resources
  - a renamed template heading appearing in Contents

  Verify with `uv run pytest -q`

## 3. Documentation

- [x] 3.1 In CONTRIBUTING.md's "Checks and README" section, say that `README.md` is generated from `data/` and `templates/README.template.md`, and that prose changes go in the template. Verify that the text reads correctly and that `rg -n "README.template.md" CONTRIBUTING.md` finds it

## 4. Integration

- [x] 4.1 Run all local gates (`ruff check .`, `ruff format --check .`, `pytest -q`, `scripts/validate_data.py`, `scripts/build_readme.py --check`, `scripts/validate_data.py --reconcile-bookmarks`) and `git diff --check`. Confirm that `git diff main -- README.md` is only the comment line, then commit on `refactor/readme-template`

## Workflow follow-up

- Open a PR against `main`, wait for `CI result` to pass, and merge if the owner asks.
- Archive `readme-markdown-template` once it is merged, or in the PR before merging, as done for the rename.
