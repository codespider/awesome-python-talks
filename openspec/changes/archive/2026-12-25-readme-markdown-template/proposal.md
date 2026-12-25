# Proposal: Render the README from a Markdown template

## Why

`scripts/build_readme.py` holds the README's prose (the banner line, the badge, the introduction, the story, the Contributing and License text) as Python string constants with `\` line continuations, and it holds the section layout as list concatenation in `render()`. Editing a sentence means editing Python, and you can't preview the prose as Markdown. The owner wants prose and layout in a Markdown file, with Python producing only the data-driven parts, and without adding a templating dependency.

## What Changes

- Add `templates/README.template.md`. It holds the README's fixed text and section order, written as Markdown, with `$placeholders` for generated blocks.
- `build_readme.py` renders the template with the standard library's `string.Template.substitute()`, so a missing or malformed placeholder fails the build. Python produces only the data-driven blocks:
  - the statistics line
  - the Contents list
  - the category tables
  - the Additional Resources and Related Collections sections, which appear only when they have entries
- The Contents list is derived from the `##` headings in the rendered output. Renaming or adding a fixed section in the template updates Contents without any Python change.
- A test checks that every placeholder appears exactly once in the template, and that the template uses no other placeholders.
- The only change to the generated `README.md` is its first line. The generated-file comment now names the template as a source.
- CONTRIBUTING.md tells contributors to edit the template, not `README.md`, for prose changes.
- Unchanged: the dataset, validation, escaping, sorting, anchors, emojis, `--check` behaviour and dependencies.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `readme-generation`:
  - The generator reads a Markdown template as well as the dataset.
  - The badge and the owner-supplied text are fixed in that template instead of in Python strings.
  - A new requirement sets the template's placeholder contract.

## Impact

- New: `templates/README.template.md`.
- Changed: `scripts/build_readme.py` (the prose constants and the layout in `render()` are removed), `tests/test_build_readme.py`, `README.md` (first line only) and `CONTRIBUTING.md` (one sentence).
- No new dependencies. CI is unchanged: `build_readme.py --check` already catches a stale README, including after template edits.
