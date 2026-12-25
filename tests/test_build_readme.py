"""README generator tests. Fixtures are small and synthetic; no test depends on the real collection size."""

import re

import build_readme
import pytest
import yaml
from build_readme import TemplateError, build, esc, fmt_duration, github_anchor, main, placeholders, render, stats
from validate_data import CATEGORIES, load_data


def talk(
    title, year=2017, category="Advanced Python", url=None, speakers=("Ada Lovelace",), duration=1500, alts=(), event="PyCon US"
):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return {
        "title": title,
        "speakers": list(speakers),
        "event": event,
        "year": year,
        "duration_seconds": duration,
        "category": category,
        "tags": ["example"],
        "url": url or f"https://www.youtube.com/watch?v={slug}",
        "alternative_urls": list(alts),
    }


def resource(title, type_, url, authors=()):
    return {"title": title, "type": type_, "authors": list(authors), "tags": ["example"], "url": url}


def write_data(tmp_path, talks, resources=(), excluded=()):
    d = tmp_path / "data"
    d.mkdir(exist_ok=True)
    talks = sorted(talks, key=lambda e: (e["category"], e["title"].casefold()))
    resources = sorted(resources, key=lambda e: (e["type"], e["title"].casefold()))
    excluded = sorted(excluded, key=lambda e: e["url"])
    for name, entries in (("talks", talks), ("resources", resources), ("excluded", excluded)):
        (d / f"{name}.yaml").write_text(yaml.safe_dump(list(entries), sort_keys=False, allow_unicode=True), encoding="utf-8")
    return d


def section(md, heading):
    """Body of a '## heading' section (heading text optionally preceded by an icon) up to the next '## ' heading."""
    m = re.search(rf"^## (?:\S+ )?{re.escape(heading)}\n(.*?)(?=^## |\Z)", md, flags=re.M | re.S)
    return m.group(1) if m else None


def headings(md, level="##"):
    return re.findall(rf"^{level} (.+)$", md, flags=re.M)


def internal_link_problems(md, root=None):
    """In-page anchors that match no heading, and relative paths that do not exist (if root is given)."""
    anchors = [github_anchor(h) for h in re.findall(r"^#{1,6} (.+)$", md, flags=re.M)]
    problems = [f"duplicate anchor {a}" for a in set(anchors) if anchors.count(a) > 1]
    problems += [f"#{a}" for a in re.findall(r"\]\(#([^)]+)\)", md) if a not in anchors]
    if root is not None:
        for target in re.findall(r"\]\((?!#|https?://)([^)\s]+)(?: \"[^\"]*\")?\)", md):  # optional "title"
            if not (root / target).exists():
                problems.append(target)
    return problems


def table_rows(md, heading):
    return [line for line in section(md, heading).splitlines() if line.startswith("| [")]


# --- formatting ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "seconds, expected",
    [(1538, "25:38"), (330, "05:30"), (59, "00:59"), (3600, "1:00:00"), (10913, "3:01:53"), (None, "—")],
)
def test_fmt_duration(seconds, expected):
    assert fmt_duration(seconds) == expected


def test_escaping_special_characters():
    assert esc("a | b") == r"a \| b"
    assert esc("[draft] *bold* _x_ `code` <tag>") == r"\[draft\] \*bold\* \_x\_ \`code\` \<tag\>"
    assert esc("back\\slash") == r"back\\slash"
    assert esc("multi\n  line") == "multi line"


def test_escaped_title_keeps_table_shape_and_link():
    md = render([talk("Pipes | and [brackets]", url="https://example.com/a_(b)")], [])
    row = table_rows(md, "Advanced Python")[0]
    assert len(re.split(r"(?<!\\)\|", row)) == 7  # unescaped pipes delimit exactly five cells
    assert r"[Pipes \| and \[brackets\]](https://example.com/a_%28b%29)" in row


@pytest.mark.parametrize(
    "heading, anchor",
    [
        ("\U0001f4ca Data Science & Databases", "-data-science--databases"),  # emoji + ampersand
        ("\U0001f3d7\ufe0f Software Design & Architecture", "-software-design--architecture"),  # variation selector
        ("\u26a1 Advanced Python", "-advanced-python"),
        ("\U0001f4da Additional Resources", "-additional-resources"),
        ("The Story Behind This Collection", "the-story-behind-this-collection"),
        ("Books and Articles", "books-and-articles"),
        ("A Python \u00c6sthetic", "a-python-\u00e6sthetic"),  # non-ASCII letters are kept, as on GitHub
    ],
)
def test_github_anchor_rules(heading, anchor):
    assert github_anchor(heading) == anchor


def test_every_registered_category_has_an_icon_and_a_valid_anchor():
    assert set(build_readme.CATEGORY_EMOJI) == set(CATEGORIES)
    for category in CATEGORIES:
        heading = build_readme.category_heading(category)
        assert heading == f"{build_readme.CATEGORY_EMOJI[category]} {category}"
        assert re.fullmatch(r"-[a-z0-9-]+", github_anchor(heading))


def test_missing_category_icon_falls_back_to_plain_heading(monkeypatch):
    monkeypatch.delitem(build_readme.CATEGORY_EMOJI, "Advanced Python")
    md = render([talk("A")], [])
    assert "Advanced Python" in headings(md)
    assert "- [Advanced Python](#advanced-python) (1)" in md
    assert internal_link_problems(md) == []


# --- structure ----------------------------------------------------------------------------


def test_render_is_deterministic():
    talks = [talk("B Talk"), talk("A Talk", category="Python in Production")]
    assert render(talks, []) == render(list(reversed(talks)), [])


def test_categories_follow_taxonomy_order_and_empty_ones_are_omitted():
    md = render([talk("P", category="Python in Production"), talk("L", category="Python Language & Idioms")], [])
    found = headings(md)
    assert found.index("\U0001f40d Python Language & Idioms") < found.index("\U0001f3e2 Python in Production")
    assert not any(h.endswith("Advanced Python") for h in found)
    assert "#-advanced-python" not in md


def test_contents_anchors_resolve_to_rendered_headings():
    md = render(
        [talk("A"), talk("B", category="Testing & Code Quality")],
        [resource("R", "curated-list", "https://x.example.com"), resource("S", "book", "https://s.example.com")],
    )
    anchors = re.findall(r"\]\(#([^)]+)\)", section(md, "Contents"))
    assert len(anchors) == 7 and internal_link_problems(md) == []
    assert "- [\u26a1 Advanced Python](#-advanced-python) (1)" in md
    assert "- [\U0001f9ea Testing & Code Quality](#-testing--code-quality) (1)" in md
    assert "- [\U0001f4da Additional Resources](#-additional-resources)" in md
    assert "- [\U0001f517 Related Collections](#-related-collections)" in md
    assert "- [The Story Behind This Collection](#the-story-behind-this-collection)" in md


def test_sorting_year_descending_title_then_unknown_last():
    talks = [talk("Zeta", 2012), talk("Alpha", None), talk("Beta", 2017), talk("alpha two", 2017)]
    titles = [re.match(r"\| \[([^\]]+)\]", r).group(1) for r in table_rows(render(talks, []), "Advanced Python")]
    assert titles == ["alpha two", "Beta", "Zeta", "Alpha"]


def test_unknown_metadata_and_multiple_speakers():
    md = render(
        [
            talk("Pair", speakers=["Augie Fackler", "Nathaniel Manista"]),
            talk("Unknown", speakers=[], year=None, duration=None, event=None),
        ],
        [],
    )
    rows = table_rows(md, "Advanced Python")
    assert "| Augie Fackler, Nathaniel Manista |" in rows[0]
    assert rows[1].endswith("| — | — | — | — |")


def test_alternatives_only_when_useful():
    archive_primary = talk(
        "Archived",
        url="https://archive.org/details/x",
        alts=["https://pyvideo.org/x.html", "https://www.youtube.com/watch?v=alt"],
    )
    pyvideo_only = talk("Indexed", alts=["https://pyvideo.org/y.html"])
    same_platform = talk("Same", alts=["https://www.youtube.com/watch?v=other"])
    md = render([archive_primary, pyvideo_only, same_platform], [])
    assert "([YouTube](https://www.youtube.com/watch?v=alt))" in md
    assert "pyvideo.org" not in md
    assert "watch?v=other" not in md


def test_no_raw_urls_tags_or_platform_labels_for_primary_links():
    md = render([talk("A")], [])
    row = table_rows(md, "Advanced Python")[0]
    assert re.sub(r"\]\([^)]*\)", "]", row).count("http") == 0
    assert "example" not in row and "YouTube" not in row


def test_resources_grouped_with_attribution_and_collections_note():
    md = render(
        [talk("A")],
        [
            resource("A Book", "book", "https://b.example.com", ["David Beazley", "Brian Jones"]),
            resource("owner/tool", "repository", "https://github.com/owner/tool"),
            resource("other/list", "curated-list", "https://github.com/other/list"),
        ],
    )
    additional = section(md, "Additional Resources")
    assert "### Books and Articles" in additional and "by David Beazley, Brian Jones" in additional
    assert "### Other Resources" in additional and "owner/tool" in additional
    related = section(md, "Related Collections")
    assert "other/list" in related and "not affiliated" in related
    assert md.index("## \u26a1 Advanced Python") < md.index("## \U0001f4da Additional Resources")


def test_resource_sections_omitted_when_empty():
    md = render([talk("A")], [])
    assert section(md, "Additional Resources") is None and section(md, "Related Collections") is None
    assert "additional-resources" not in md and "related-collections" not in md


GENERATED_NOTE = "<!-- Generated by scripts/build_readme.py from data/ and templates/README.template.md. Do not edit by hand. -->"
INTRODUCTION = (
    "A personal collection of Python talks, conference presentations and tutorials I've gathered over the years, "
    "covering everything from Python idioms and internals to software architecture and engineering practices."
)
STORY = [
    "Back in 2017, I had accumulated dozens of Python talks in my Chrome bookmarks. I wanted a better way to organise "
    "them and an excuse to experiment with Jupyter notebooks.",
    "A few lines of Python and BeautifulSoup later, this repository was born.",
    "Nine years later, while revisiting some of my old projects, I rediscovered this collection. Many of the talks "
    "covering software design, Python idioms and engineering practices were still relevant, so I decided to clean up "
    "the bookmarks and share them in a more accessible format.",
    "The [original Jupyter notebook](archive/2017/parse_video_links.ipynb) is preserved in the repository.",
]

EMOJI = re.compile(r"[\u2600-\u27bf\U0001F300-\U0001FAFF\ufe0f]")


def test_fixed_sections_and_restraint():
    md = render(
        [talk("A")], [resource("B", "book", "https://b.example.com"), resource("L", "curated-list", "https://l.example.com")]
    )
    assert headings(md)[-3:] == ["The Story Behind This Collection", "Contributing", "License"]
    assert "Origins" not in md
    assert section(md, "The Story Behind This Collection").strip() == "\n\n".join(STORY)
    assert "(CONTRIBUTING.md)" in section(md, "Contributing")
    license_text = section(md, "License")
    assert "(LICENSE)" in license_text and "(LICENSE-CC-BY-4.0)" in license_text and "not covered" in license_text
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", md)  # no timestamps
    assert md.endswith("\n") and not md.endswith("\n\n") and "\r" not in md


def test_emojis_only_on_headings_and_contents_entries():
    md = render([talk("A"), talk("B", category="Python in Production")], [resource("B", "book", "https://b.example.com")])
    for line in md.splitlines():
        if EMOJI.search(line):
            assert line.startswith("## ") or re.match(r"- \[[^\]]+\]\(#", line), line
    assert "## \U0001f4da Additional Resources" in md
    for plain in ("Contents", "The Story Behind This Collection", "Contributing", "License"):
        assert plain in headings(md)  # exact heading text: no icon


def test_head_banner_badge_introduction_then_stats():
    talks = [talk("A")]
    md = render(talks, [])
    workflow = "https://github.com/codespider/awesome-python-talks/actions/workflows/ci.yml"
    blocks = md.split("\n\n")
    assert blocks[0] == GENERATED_NOTE
    assert blocks[1] == (
        '# ![Awesome Python Talks](assets/banner.png "A speaker presenting the Python logo to a conference audience")'
    )
    assert blocks[2] == f"[![CI]({workflow}/badge.svg?branch=main)]({workflow})"
    assert blocks[3] == INTRODUCTION
    assert blocks[4] == stats(talks, [])
    assert blocks[5].startswith("## Contents")
    assert re.findall(r"^# .*$", md, flags=re.M) == [blocks[1]]  # the banner is the only H1; no duplicate title
    assert re.findall(r"!\[", md) == ["![", "!["]  # exactly two images: banner, then the CI badge
    assert "shields.io" not in md and "badgen" not in md


def test_owner_supplied_editorial_text_is_verbatim():
    md = render([talk("A")], [])
    assert INTRODUCTION in md.split("\n\n")
    assert section(md, "The Story Behind This Collection").strip().split("\n\n") == STORY


# --- statistics -----------------------------------------------------------------------------


def test_stats_follow_the_data():
    talks = [talk("A", 2009), talk("B", 2019, category="Python in Production"), talk("C", None)]
    assert stats(talks, [resource("R", "book", "https://r.example.com")]) == (
        "3 talks in 2 categories, presented between 2009 and 2019, plus 1 supplementary resource."
    )


def test_stats_without_years_or_resources():
    assert stats([talk("A", None)], []) == "1 talk in 1 category."
    assert stats([talk("A", 2015), talk("B", 2015)], []) == "2 talks in 1 category, presented in 2015."


def test_stats_line_matches_real_data():
    data = load_data()
    md = render(data["talks"], data["resources"])
    assert stats(data["talks"], data["resources"]) in md
    assert f"{len(data['talks'])} talk" in md


# --- validation gate, exclusions, --check ------------------------------------------------------


def test_duplicate_urls_block_generation(tmp_path):
    d = write_data(
        tmp_path, [talk("One", url="https://www.youtube.com/watch?v=dup"), talk("Two", url="https://www.youtube.com/watch?v=dup")]
    )
    with pytest.raises(ValueError, match="duplicate URL"):
        build(d)
    readme = tmp_path / "README.md"
    assert main([], readme=readme, data_dir=d) == 1
    assert not readme.exists()


def test_excluded_urls_are_never_rendered(tmp_path):
    gone = "https://www.youtube.com/watch?v=gone"
    d = write_data(tmp_path, [talk("Kept")], excluded=[{"url": gone, "reason": "removed", "replaced_by": None}])
    assert gone not in build(d)
    # publishing an excluded URL is rejected rather than rendered
    d = write_data(
        tmp_path, [talk("Kept"), talk("Gone", url=gone)], excluded=[{"url": gone, "reason": "removed", "replaced_by": None}]
    )
    with pytest.raises(ValueError, match="excluded URL"):
        build(d)


def test_check_mode(tmp_path):
    d = write_data(tmp_path, [talk("A")])
    readme = tmp_path / "README.md"
    assert main(["--check"], readme=readme, data_dir=d) == 1  # missing
    assert main([], readme=readme, data_dir=d) == 0
    first = readme.read_bytes()
    assert main([], readme=readme, data_dir=d) == 0
    assert readme.read_bytes() == first  # idempotent
    assert main(["--check"], readme=readme, data_dir=d) == 0
    write_data(tmp_path, [talk("A"), talk("B")])
    assert main(["--check"], readme=readme, data_dir=d) == 1  # stale
    assert readme.read_bytes() == first  # --check never writes


def test_generation_reads_only_data(tmp_path, monkeypatch):
    d = write_data(tmp_path, [talk("A")])
    monkeypatch.setattr(build_readme, "ROOT", tmp_path / "nowhere")
    assert "| [A](" in build(d)


def test_committed_readme_is_current():
    assert main(["--check"]) == 0


def test_committed_readme_internal_links_resolve():
    from validate_data import ROOT

    md = (ROOT / "README.md").read_text(encoding="utf-8")
    assert internal_link_problems(md, root=ROOT) == []
    assert re.findall(r"\]\(#", md)  # there are in-page links to check


def test_banner_is_a_2048_by_512_png():
    import struct

    from validate_data import ROOT

    data = (ROOT / "assets" / "banner.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
    assert struct.unpack(">II", data[16:24]) == (2048, 512)


def test_contributing_example_entry_is_valid():
    from validate_data import ROOT, validate_schema

    text = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    example = yaml.safe_load(re.search(r"```yaml\n(.*?)```", text, flags=re.S).group(1))
    data = {"talks": example, "resources": [], "excluded": []}
    assert validate_schema(data) == []
    for category in CATEGORIES:
        assert category in text


def test_invalid_yaml_blocks_generation_with_location(tmp_path, capsys):
    d = tmp_path / "data"
    d.mkdir()
    (d / "talks.yaml").write_text("- title: A\n  url: x: y\n", encoding="utf-8")
    (d / "resources.yaml").write_text("[]\n", encoding="utf-8")
    (d / "excluded.yaml").write_text("[]\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    assert main([], readme=readme, data_dir=d) == 1
    err = capsys.readouterr().err
    assert "talks.yaml:2:9: invalid YAML" in err
    assert not readme.exists()


def test_programming_errors_in_rendering_are_not_swallowed(tmp_path, monkeypatch):
    def boom(talks, resources):
        raise ValueError("bug in render")

    monkeypatch.setattr(build_readme, "render", boom)
    with pytest.raises(ValueError, match="bug in render"):
        main([], readme=tmp_path / "README.md")


# --- README template ------------------------------------------------------------------------


def template_text():
    return build_readme.TEMPLATE_PATH.read_text(encoding="utf-8")


def test_template_uses_each_placeholder_exactly_once():
    text = template_text()
    assert sorted(placeholders(text)) == sorted(build_readme.PLACEHOLDERS)
    assert build_readme.Template(text).is_valid()


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda t: t.replace("$stats", "$stats $unknown"), "$unknown is unknown"),
        (lambda t: t.replace("$collections", ""), "$collections appears 0 times"),
        (lambda t: t.replace("$stats", "$stats\n\n$stats"), "$stats appears 2 times"),
        (lambda t: t + "\nCosts $5.\n", "malformed placeholder"),
    ],
)
def test_bad_template_fails_and_leaves_readme_untouched(tmp_path, monkeypatch, capsys, edit, message):
    bad = tmp_path / "README.template.md"
    bad.write_text(edit(template_text()), encoding="utf-8")
    monkeypatch.setattr(build_readme, "TEMPLATE_PATH", bad)
    d = write_data(tmp_path, [talk("A")])
    readme = tmp_path / "README.md"
    readme.write_text("old\n", encoding="utf-8")
    assert main([], readme=readme, data_dir=d) == 1
    assert message in capsys.readouterr().err
    assert readme.read_text(encoding="utf-8") == "old\n"
    with pytest.raises(TemplateError):
        render([talk("A")], [], edit(template_text()))


def test_dollar_sign_in_data_is_literal():
    md = render([talk("Hosting for $5 a month")], [resource("Save $$ with ${x}", "book", "https://b.example.com")])
    assert "Hosting for $5 a month" in md
    assert "Save $$ with ${x}" in md


@pytest.mark.parametrize(
    "resources",
    [
        [],
        [resource("B", "book", "https://b.example.com")],
        [resource("L", "curated-list", "https://l.example.com")],
        [resource("B", "book", "https://b.example.com"), resource("L", "curated-list", "https://l.example.com")],
    ],
)
def test_optional_sections_leave_no_gaps(resources):
    md = render([talk("A")], resources)
    assert "\n\n\n" not in md
    assert md.endswith("\n") and not md.endswith("\n\n")


def test_contents_follows_template_headings():
    md = render([talk("A")], [], template_text().replace("## Contributing", "## Get Involved"))
    assert "- [Get Involved](#get-involved)" in md
    assert "Contributing" not in headings(md)
