# Design

## Context

`render()` in `scripts/build_readme.py` builds the README as a list of lines. Fixed text comes from module constants: `GENERATED_NOTE`, `BANNER*`, `BADGE` (with `REPOSITORY`, `CI_WORKFLOW` and `DEFAULT_BRANCH`), `INTRODUCTION`, `STORY`, `STORY_HEADING`, `CONTRIBUTING` and `LICENSE`. The Contents list is built from a hand-maintained `extra_sections` list that repeats those heading names. The tests read `INTRODUCTION`, `STORY` and `GENERATED_NOTE` from the module. The README has no fenced code blocks.

## Goals / Non-Goals

**Goals:**
- Every unconditional piece of README text is edited in one Markdown file.
- No new dependency.
- The generated README is byte-identical except for its first-line comment.

**Non-Goals:**
- No change to escaping, sorting, anchors, emojis or the dataset.
- Text inside the conditional sections stays in Python: the emoji section headings, the `### Books and Articles` and `### Other Resources` subheadings, and the Related Collections note. Those sections must disappear when empty, and a template without conditionals can't express that. Supporting it would mean sub-templates or a template language, which is more machinery than one sentence and three headings justify.

## Decisions

1. **File: `templates/README.template.md`.**
   - Keeping `.md` gives editor and GitHub preview.
   - The `.template` infix makes clear that this isn't a README for the folder, and that it isn't the published README.
   - Paragraphs stay on single lines, as they are today, so the output bytes don't change. Editors soft-wrap them.
   - *Alternatives:* `README.md.tmpl` loses Markdown tooling. A file in `scripts/` mixes content into code.
2. **`string.Template.substitute()`, never `safe_substitute()`.**
   - A missing value raises `KeyError`, and a stray `$` raises `ValueError`.
   - Substituted values are not re-scanned, so a `$` in the data is output literally.
   - *Alternative, Jinja2:* the extra dependency and whitespace settings are not needed for flat substitution (see the earlier research).
3. **Empty blocks.**
   - Each placeholder sits on its own line between blank lines.
   - After substitution, runs of three or more newlines collapse to two. This is safe because the README contains no code blocks, where blank lines would matter.
   - A test asserts that the output never contains `\n\n\n`.
   - *Alternative:* blocks could carry their own trailing separators. That's fragile, because the template's spacing would then depend on Python.
4. **Contents from the rendered headings.**
   - Render once with `$contents` set to a sentinel string.
   - Collect the `## ` lines that follow `## Contents`. Category headings get their talk count from a `heading → count` map.
   - Replace the sentinel. Assert that it occurs exactly once.
   - This removes `STORY_HEADING` and the `extra_sections` duplication.
5. **API.**
   - `render(talks, resources, template=None)` reads `TEMPLATE_PATH` when `template` is `None`, so tests can inject templates such as one containing `$unknown`.
   - `main()` treats `KeyError` and `ValueError` raised during rendering like `DataError`: it prints an error, exits 1 and writes nothing.
6. **Placeholder test.**
   - `Template.pattern.finditer()` over the template counts `named`/`braced` matches, so it catches duplicates (`get_identifiers()` would de-duplicate them). The expected set is exactly the five placeholders.
   - `is_valid()` must be true.
7. **Tests that used the module constants.** The owner-approved introduction and story stay asserted as literal strings in the test file, checked against the rendered README. This is the guard that keeps the editorial text verbatim.

## Risks / Trade-offs

- [Someone edits `README.md` instead of the template] → `--check` fails in CI. The generated-file comment and CONTRIBUTING.md both name the template.
- [The blank-line collapse would alter a future fenced code block] → No code block exists now. The design records the constraint so a future change can revisit it.
- [A `$` in template prose, such as a price, raises `ValueError`] → It must be written `$$`. The test's `is_valid()` check and the build both fail loudly.
