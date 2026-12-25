# Contributing

Thanks for helping improve Awesome Python Talks. The process is deliberately lightweight: edit a YAML file, run two commands, and open a pull request.

## What belongs here

- **Talks, conference presentations and tutorials about Python** that a working software engineer would learn from.
- **Substance over popularity.** Prefer technically deep, well-explained talks that are still relevant, or that have lasting historical value.
- **Original and official recordings.** Link the conference or organiser's own upload where one exists, not a re-upload. Mirrors such as pyvideo.org or the Internet Archive can go in `alternative_urls`.
- **Not accepted:** product pitches and promotional content, paywalled or login-only videos, unauthorised re-uploads, and duplicates of a talk that is already listed. Search `data/talks.yaml` for the title and the URL before adding one.

Books, articles and other lists of talks are welcome too, as supplementary resources in `data/resources.yaml`. The main focus of the collection stays on talks.

## Adding or correcting a talk

1. Edit `data/talks.yaml`. Keep entries sorted by `category`, then `title`; the validator tells you if the order is wrong.
2. Use only information you can verify from a public source, such as the video page, the conference schedule or pyvideo.org. If something is unknown, use `null`, or `[]` for speakers. Do not guess.
3. Run the checks and regenerate the README (see below), then open a pull request with both the YAML change and the regenerated `README.md`.

Example entry:

```yaml
- title: Stop Writing Classes
  speakers:
  - Jack Diederich
  event: PyCon US
  year: 2012
  duration_seconds: 1649
  category: Software Design & Architecture
  tags:
  - classes
  - simplicity
  url: https://www.youtube.com/watch?v=o9pEzgHorH0
  alternative_urls: []
```

| Field | Meaning |
|---|---|
| `title` | The talk's actual title, without the event name or platform suffixes. |
| `speakers` | A list of names; `[]` if unknown. |
| `event` | The conference or meetup name, without the year, e.g. `PyCon US`. `null` if unknown. |
| `year` | The year the talk was **presented**, not the upload year. `null` if unknown. |
| `duration_seconds` | The length of the recording in seconds, or `null`. |
| `category` | Exactly one of the categories listed below. |
| `tags` | Lowercase kebab-case topics, e.g. `context-managers`. |
| `url` | The primary recording, preferably the official one. |
| `alternative_urls` | Other legitimate copies of the same recording. |

Categories, in README order: Python Language & Idioms, Advanced Python, Software Design & Architecture, Testing & Code Quality, Data Science & Databases, Packaging & Deployment, Python in Production. Use the names exactly as written, without emojis. The README adds the icons.

Resources in `data/resources.yaml` use `title`, `type` (one of `article`, `book`, `documentation`, `repository`, `curated-list`, `discussion`), `authors`, `tags` and `url`. Give GitHub projects an `owner/repo` title.

### Choosing a category

- Categories describe the **technical subject** of a talk. Formats such as keynote, tutorial, workshop, webinar, lightning talk or meetup talk go in `tags` (`keynote`, `tutorial`, `workshop`, `webinar`, `lightning-talk`, `meetup`).
- Give each talk **exactly one** category: its primary subject. Do not list a talk twice. Use tags for secondary topics.
- Keep the official title as published. For example, a keynote about testing goes under Testing & Code Quality with a `keynote` tag, and "Keynote:" stays in its title.
- There are no catch-all categories. Propose a new category only when several talks share a subject that no existing category covers. Categories are never left empty.

## Checks and README

You need [uv](https://docs.astral.sh/uv/); [just](https://just.systems/) is optional. `just sync` installs the locked dependencies, `just check` runs every check below offline, and `just ci-checks` is the full local equivalent of CI. From the repository root:

```sh
uv run ruff check .                                           # lint
uv run ruff format --check .                                  # formatting (fix with: uv run ruff format .)
uv run pytest -q                                              # unit tests (offline)
uv run python scripts/validate_data.py                        # schema, duplicates, exclusions (offline)
uv run python scripts/build_readme.py --check                 # fails if README.md is out of date
uv run python scripts/validate_data.py --reconcile-bookmarks  # every 2017 bookmark is still accounted for
uv run python scripts/build_readme.py                         # regenerate README.md (offline)
```

Never edit `README.md` by hand. It is generated from `data/` and `templates/README.template.md`. To change the README's wording or fixed sections, edit the template (write a literal `$` as `$$`) and regenerate.

The reconciliation check only concerns the historical 2017 bookmarks in `archive/2017/`. New talks need no bookmark, and entries added later can be edited or removed freely. Only when you remove a talk or resource that came from those 2017 bookmarks must you add its URL to `data/excluded.yaml` with a short reason.

## Continuous integration

Every pull request to `main`, and every push to `main`, runs the CI workflow. It runs the first six commands above (everything except regeneration), each as a separate step, so a failure names the check. It runs offline after installing the locked dependencies, and it never changes or commits files. A final **CI result** check passes only if all of them passed, and pushing a new commit to a pull request cancels the run for the previous one.

- **README is out of date:** run `uv run python scripts/build_readme.py` and commit the updated `README.md` together with your data change.
- **Formatting fails:** run `uv run ruff format .` and commit the result.
- **Why links are not checked in CI:** linked sites rate-limit, block automated requests or go down temporarily. A contribution should not fail because of someone else's site, so link checking is a separate, on-demand command (see below).

## Broken links

Open an issue with the talk title, the broken URL, and what you saw (for example "Video unavailable" or "page not found"). If you know of an official or otherwise legitimate copy of the **same** recording, include it. A different talk on the same topic is not a replacement.

Maintainers can check every link in the dataset on request. This needs network access and an extra dependency group, and is not part of the normal checks:

```sh
uv run --group linkcheck python scripts/check_links.py
```

A resource that is gone for good is moved to `data/excluded.yaml` with a short reason, so it is not added again.

## Licensing

By contributing, you agree that your changes to code are licensed under the MIT License and your changes to `data/` and documentation under CC BY 4.0. See the License section of the README.
