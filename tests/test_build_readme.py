"""README generator tests. Fixtures are small and synthetic; no test depends on the real collection size."""

import re

import build_readme
import pytest
import yaml
from build_readme import build, esc, fmt_duration, github_anchor, main, render, stats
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
    """Body of a '## heading' section up to the next '## ' heading."""
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", md, flags=re.M | re.S)
    return m.group(1) if m else None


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


def test_github_anchor_for_every_category():
    for category in CATEGORIES:
        anchor = github_anchor(category)
        assert re.fullmatch(r"[a-z0-9-]+", anchor)
    assert github_anchor("Data Engineering and Data Science") == "data-engineering-and-data-science"
    assert github_anchor("Additional Resources") == "additional-resources"


# --- structure ----------------------------------------------------------------------------


def test_render_is_deterministic():
    talks = [talk("B Talk"), talk("A Talk", category="Keynotes")]
    assert render(talks, []) == render(list(reversed(talks)), [])


def test_categories_follow_taxonomy_order_and_empty_ones_are_omitted():
    md = render([talk("K", category="Keynotes"), talk("F", category="Python Fundamentals and Idioms")], [])
    headings = re.findall(r"^## (.+)$", md, flags=re.M)
    assert headings.index("Python Fundamentals and Idioms") < headings.index("Keynotes")
    assert "Python Internals" not in headings and "Advanced Python" not in headings
    assert "#python-internals" not in md


def test_contents_anchors_resolve_to_rendered_headings():
    md = render([talk("A"), talk("B", category="Web Development")], [resource("R", "curated-list", "https://x.example.com")])
    headings = {github_anchor(h) for h in re.findall(r"^#{2,3} (.+)$", md, flags=re.M)}
    anchors = re.findall(r"\]\(#([^)]+)\)", section(md, "Contents"))
    assert anchors and all(a in headings for a in anchors)
    assert "- [Advanced Python](#advanced-python) (1)" in md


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
    assert md.index("## Advanced Python") < md.index("## Additional Resources")


def test_resource_sections_omitted_when_empty():
    md = render([talk("A")], [])
    assert "## Additional Resources" not in md and "## Related Collections" not in md
    assert "#additional-resources" not in md


def test_fixed_sections_and_restraint():
    md = render([talk("A")], [])
    headings = re.findall(r"^## (.+)$", md, flags=re.M)
    assert headings[-3:] == ["Origins", "Contributing", "License"]
    assert "(archive/2017/parse_video_links.ipynb)" in section(md, "Origins")
    assert "(CONTRIBUTING.md)" in section(md, "Contributing")
    license_text = section(md, "License")
    assert "(LICENSE)" in license_text and "(LICENSE-CC-BY-4.0)" in license_text and "not covered" in license_text
    assert not re.search(r"[\U0001F300-\U0001FAFF]", md)  # no emoji
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", md)  # no timestamps
    assert md.endswith("\n") and not md.endswith("\n\n") and "\r" not in md


def test_single_ci_badge_directly_below_title():
    md = render([talk("A")], [])
    workflow = "https://github.com/codespider/awesome-python-talks/actions/workflows/ci.yml"
    lines = md.splitlines()
    title = lines.index("# Awesome Python Talks")
    assert lines[title + 1] == ""
    assert lines[title + 2] == f"[![CI]({workflow}/badge.svg?branch=master)]({workflow})"
    assert lines[title + 3] == ""
    assert re.findall(r"!\[", md) == ["!["]  # exactly one image in the whole README
    assert "shields.io" not in md and "badgen" not in md


# --- statistics -----------------------------------------------------------------------------


def test_stats_follow_the_data():
    talks = [talk("A", 2009), talk("B", 2019, category="Keynotes"), talk("C", None)]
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
