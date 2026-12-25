"""Generate README.md from the curated dataset (data/talks.yaml, data/resources.yaml) and the README template.

The README's fixed text and section order live in templates/README.template.md; this script fills its
$placeholders with the data-driven blocks using string.Template.substitute().

Deterministic and offline: no network, no timestamps, never reads archive/ or reports/.
Refuses to write when the dataset fails validation or the template is malformed.

    uv run python scripts/build_readme.py           # write README.md
    uv run python scripts/build_readme.py --check   # exit 1 if README.md is out of date
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_data import CATEGORIES, ROOT, DataError, load_data, validate  # noqa: E402

README = ROOT / "README.md"
TEMPLATE_PATH = ROOT / "templates" / "README.template.md"
PLACEHOLDERS = ("stats", "contents", "categories", "resources", "collections")
COMMAND = "uv run python scripts/build_readme.py"
EM_DASH = "—"
_CONTENTS_SENTINEL = "\x00contents\x00"  # stands in for $contents until the headings are known

# Presentation only: emojis never appear in data/. Every category in CATEGORIES should have one (enforced by
# tests); a missing entry falls back to a plain heading instead of failing.
CATEGORY_EMOJI = {
    "Python Language & Idioms": "\U0001f40d",  # 🐍
    "Advanced Python": "\u26a1",  # ⚡
    "Software Design & Architecture": "\U0001f3d7\ufe0f",  # 🏗️
    "Testing & Code Quality": "\U0001f9ea",  # 🧪
    "Data Science & Databases": "\U0001f4ca",  # 📊
    "Packaging & Deployment": "\U0001f4e6",  # 📦
    "Python in Production": "\U0001f3e2",  # 🏢
}
ADDITIONAL_RESOURCES = "\U0001f4da Additional Resources"  # 📚
RELATED_COLLECTIONS = "\U0001f517 Related Collections"  # 🔗

BOOKS_AND_ARTICLES = ("book", "article", "documentation")
OTHER_RESOURCES = ("repository", "discussion")
COLLECTIONS = ("curated-list",)

COLLECTIONS_NOTE = (
    "Other lists of talks and learning resources. They are independent projects with their own maintainers "
    "and are not affiliated with this collection."
)

VIDEO_PLATFORMS = {
    "youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "vimeo.com": "Vimeo",
    "archive.org": "Internet Archive",
}

# --- formatting helpers ---------------------------------------------------------------------

_MD_SPECIAL = re.compile(r"([\\|*_`\[\]<>])")


def esc(text: str) -> str:
    """Escape Markdown so dataset text cannot break tables, links or emphasis."""
    return _MD_SPECIAL.sub(r"\\\1", " ".join(str(text).split()))


def link_target(url: str) -> str:
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def link(text: str, url: str) -> str:
    return f"[{esc(text)}]({link_target(url)})"


def fmt_duration(seconds: int | None) -> str:
    if seconds is None:
        return EM_DASH
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def fmt_people(people: list[str]) -> str:
    return ", ".join(esc(p) for p in people) if people else EM_DASH


def github_anchor(heading: str) -> str:
    """The fragment GitHub generates for a heading: lowercase; drop everything except word characters, hyphens
    and spaces (so emojis, variation selectors and "&" go); then each space becomes a hyphen. Consecutive and
    leading hyphens are kept, e.g. "🏗️ Software Design & Architecture" -> "-software-design--architecture"."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def category_heading(category: str) -> str:
    """Heading text for a category: its emoji and name, or just the name if no emoji is registered."""
    emoji = CATEGORY_EMOJI.get(category)
    return f"{emoji} {category}" if emoji else category


def platform(url: str) -> str | None:
    host = urlsplit(url).netloc.lower().removeprefix("www.").removeprefix("m.")
    return VIDEO_PLATFORMS.get(host)


def plural(n: int, word: str, words: str | None = None) -> str:
    return f"{n} {word if n == 1 else (words or word + 's')}"


# --- sections -------------------------------------------------------------------------------


def talk_sort_key(t: dict):
    return (t["year"] is None, -(t["year"] or 0), t["title"].casefold(), t["url"])


def talk_cell(t: dict) -> str:
    cell = link(t["title"], t["url"])
    primary = platform(t["url"])
    seen = {primary}
    alts = []
    for url in t["alternative_urls"]:
        label = platform(url)
        if label and label not in seen:  # only recordings on a different video platform
            seen.add(label)
            alts.append(link(label, url))
    return cell + (f" ({', '.join(alts)})" if alts else "")


def talk_table(talks: list[dict]) -> list[str]:
    rows = ["| Talk | Speaker | Event | Year | Duration |", "|---|---|---|---|---|"]
    for t in sorted(talks, key=talk_sort_key):
        rows.append(
            f"| {talk_cell(t)} | {fmt_people(t['speakers'])} | {esc(t['event']) if t['event'] else EM_DASH} "
            f"| {t['year'] if t['year'] is not None else EM_DASH} | {fmt_duration(t['duration_seconds'])} |"
        )
    return rows


def resource_items(resources: list[dict]) -> list[str]:
    items = []
    for r in sorted(resources, key=lambda r: (r["title"].casefold(), r["url"])):
        by = f" by {fmt_people(r['authors'])}" if r["authors"] else ""
        items.append(f"- {link(r['title'], r['url'])}{by}")
    return items


def stats(talks: list[dict], resources: list[dict]) -> str:
    categories = {t["category"] for t in talks}
    years = sorted({t["year"] for t in talks if t["year"] is not None})
    line = f"{plural(len(talks), 'talk')} in {plural(len(categories), 'category', 'categories')}"
    if years:
        line += f", presented in {years[0]}" if years[0] == years[-1] else f", presented between {years[0]} and {years[-1]}"
    if resources:
        line += f", plus {plural(len(resources), 'supplementary resource')}"
    return line + "."


class TemplateError(ValueError):
    """The README template's placeholders are unknown, missing, repeated or malformed."""


def placeholders(template: str) -> list[str]:
    """Every placeholder occurrence in the template, in order and with repeats."""
    return [
        m.group("named") or m.group("braced")
        for m in Template.pattern.finditer(template)
        if m.group("named") or m.group("braced")
    ]


def check_template(template: str) -> None:
    """Raise TemplateError unless the template uses each of PLACEHOLDERS exactly once and nothing else."""
    if not Template(template).is_valid():
        raise TemplateError("README template has a malformed placeholder (write a literal $ as $$)")
    found = placeholders(template)
    problems = [f"${p} is unknown" for p in sorted(set(found) - set(PLACEHOLDERS))]
    problems += [f"${p} appears {found.count(p)} times, expected once" for p in PLACEHOLDERS if found.count(p) != 1]
    if problems:
        raise TemplateError("README template: " + "; ".join(problems))


def contents(md: str, counts: dict[str, int]) -> str:
    """Contents entries for every `## ` heading after `## Contents`; category headings show their talk count."""
    headings = re.findall(r"^## (.+)$", md, flags=re.M)
    entries = []
    for h in headings[headings.index("Contents") + 1 :]:
        count = f" ({counts[h]})" if h in counts else ""
        entries.append(f"- [{h}](#{github_anchor(h)}){count}")
    return "\n".join(entries)


def render(talks: list[dict], resources: list[dict], template: str | None = None) -> str:
    """Fill the README template. Raises TemplateError if its placeholders are unknown, missing, repeated or malformed."""
    if template is None:
        template = TEMPLATE_PATH.read_text(encoding="utf-8")
    check_template(template)
    by_category = {c: [t for t in talks if t["category"] == c] for c in CATEGORIES}
    categories = [c for c in CATEGORIES if by_category[c]]
    books = [r for r in resources if r["type"] in BOOKS_AND_ARTICLES]
    others = [r for r in resources if r["type"] in OTHER_RESOURCES]
    collections = [r for r in resources if r["type"] in COLLECTIONS]

    sections = []
    for c in categories:
        sections += ["", f"## {category_heading(c)}", ""] + talk_table(by_category[c])

    extra = []
    if books or others:
        extra.append(f"## {ADDITIONAL_RESOURCES}")
        if books:
            extra += ["", "### Books and Articles", ""] + resource_items(books)
        if others:
            extra += ["", "### Other Resources", ""] + resource_items(others)

    related = [f"## {RELATED_COLLECTIONS}", "", COLLECTIONS_NOTE, ""] + resource_items(collections) if collections else []

    md = Template(template).substitute(
        stats=stats(talks, resources),
        contents=_CONTENTS_SENTINEL,
        categories="\n".join(sections).strip("\n"),
        resources="\n".join(extra),
        collections="\n".join(related),
    )
    md = re.sub(r"\n{3,}", "\n\n", md)  # an empty block must not leave a gap; the README has no code blocks
    counts = {category_heading(c): len(by_category[c]) for c in categories}
    return md.replace(_CONTENTS_SENTINEL, contents(md, counts)).rstrip("\n") + "\n"


# --- entry point ----------------------------------------------------------------------------


def build(data_dir: Path | None = None) -> str:
    """Validate the dataset and return the README text. Raises DataError (a ValueError) on invalid data."""
    data = load_data(data_dir) if data_dir else load_data()
    errors = validate(data)
    if errors:
        raise DataError("dataset is invalid:\n" + "\n".join(f"  - {e}" for e in errors))
    return render(data["talks"], data["resources"])


def main(argv: list[str], readme: Path = README, data_dir: Path | None = None) -> int:
    try:
        text = build(data_dir)
    except (DataError, TemplateError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    current = readme.read_text(encoding="utf-8") if readme.exists() else None
    if "--check" in argv:
        if current == text:
            print(f"{readme.name} is up to date.")
            return 0
        print(f"{readme.name} is out of date. Run: {COMMAND}", file=sys.stderr)
        return 1
    if current != text:
        readme.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {readme.name}")
    else:
        print(f"{readme.name} unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
