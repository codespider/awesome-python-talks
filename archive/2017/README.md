# 2017 archive

This directory holds the original 2017 experiment that started this collection. It is kept for history only. Nothing else in the repository depends on these files: the README is generated from `data/`, and normal validation and tests run without this directory.

| File | What it is |
|---|---|
| `book_marks.html` | A Chrome bookmark export (Netscape bookmark format) of 56 Python-related links, saved in September 2017. |
| `parse_video_links.ipynb` | The original Jupyter notebook. It uses BeautifulSoup to read `book_marks.html` and writes every link, numbered, to `extracted_links.html`. Its code is unchanged since 2017. |
| `extracted_links.html` | The notebook's output. |

## Sanitisation

Before the files were moved here in 2026, the following were removed from both HTML files:

- personal YouTube playlist identifiers, plus playlist position (`list`, `index`) and playback position (`t`) parameters on individual video links
- email-campaign tracking parameters (`imm_mid`, `cmp`)
- bookmark creation timestamps (`ADD_DATE`)
- embedded favicon images (`ICON`)

Link titles, link order and every destination are unchanged. Each link still points to the same video, article or repository.

The unsanitised originals remain in the repository's git history from 2017, because history was not rewritten.

## Running the notebook

From this directory, with [uv](https://docs.astral.sh/uv/) installed:

```sh
uv run --no-project --with notebook --with beautifulsoup4 jupyter notebook parse_video_links.ipynb
```

or, without opening a browser:

```sh
uv run --no-project --with nbconvert --with ipykernel --with beautifulsoup4 \
  jupyter nbconvert --to notebook --execute parse_video_links.ipynb --output executed.ipynb
```

Running it overwrites `extracted_links.html` in this directory. The output lists the same links as the committed file; only whitespace between entries differs.
