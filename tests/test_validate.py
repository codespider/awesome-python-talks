import copy

import pytest
from ingest_bookmarks import BOOKMARKS
from validate_data import load_data, main, reconcile, validate


def talk(title="A Talk", url="https://www.youtube.com/watch?v=aaa", alts=(), category="Advanced Python", tags=("decorators",)):
    return {
        "title": title,
        "speakers": ["Someone"],
        "event": "PyCon US",
        "year": 2017,
        "duration_seconds": None,
        "category": category,
        "tags": list(tags),
        "url": url,
        "alternative_urls": list(alts),
    }


def resource(title="A List", url="https://github.com/x/list", type_="curated-list"):
    return {"title": title, "type": type_, "authors": [], "tags": ["talks"], "url": url}


BOOKMARKS_FIXTURE = [
    {"index": 0, "url": "https://www.youtube.com/watch?v=aaa"},
    {"index": 1, "url": "https://github.com/x/list"},
    {"index": 2, "url": "https://www.youtube.com/results?search_query=x"},
    {"index": 3, "url": "https://www.youtube.com/watch?v=aaa"},
    {"index": 4, "url": "https://old.example.com/article"},
]


@pytest.fixture
def good():
    return {
        "talks": [talk()],
        "resources": [resource("Moved", "https://new.example.com/article", "article"), resource()],
        "excluded": [
            {"url": "https://old.example.com/article", "reason": "moved", "replaced_by": "https://new.example.com/article"},
            {"url": "https://www.youtube.com/results?search_query=x", "reason": "search page", "replaced_by": None},
        ],
    }


# --- default validation (data only) ------------------------------------------


def test_valid_fixture(good):
    assert validate(good) == []


def test_duplicate_url_names_both_entries(good):
    good["talks"].append(talk("Another"))
    assert any("duplicate URL" in e and "A Talk" in e and "Another" in e for e in validate(good))


def test_duplicate_via_alternative_url(good):
    good["talks"].append(talk("Mirror", url="https://vimeo.com/1", alts=["https://www.youtube.com/watch?v=aaa"]))
    assert any("duplicate URL https://www.youtube.com/watch?v=aaa" in e for e in validate(good))


def test_bad_category(good):
    good["talks"][0]["category"] = "Misc"
    assert any("category 'Misc'" in e for e in validate(good))


@pytest.mark.parametrize(
    "removed",
    ["Keynotes", "Web Development", "Engineering Practices", "Python Fundamentals and Idioms", "Python Internals"],
)
def test_removed_categories_are_rejected(good, removed):
    good["talks"][0]["category"] = removed
    assert any(f"category {removed!r}" in e for e in validate(good))


def test_category_values_are_plain_text():
    from validate_data import CATEGORIES

    assert all(c.isascii() for c in CATEGORIES)  # icons belong to the README generator, not the data


def test_dangling_replaced_by(good):
    good["excluded"][0]["replaced_by"] = "https://nowhere.example.com/"
    assert any("replaced_by" in e and "not in talks.yaml or resources.yaml" in e for e in validate(good))


def test_excluded_url_cannot_be_published(good):
    good["talks"][0]["alternative_urls"] = ["https://www.youtube.com/results?search_query=x"]
    assert any("excluded URL" in e and "also used by" in e for e in validate(good))


def test_missing_key(good):
    del good["talks"][0]["year"]
    assert any("missing ['year']" in e for e in validate(good))


def test_transient_field_rejected(good):
    good["talks"][0]["status"] = "available"
    assert any("unexpected ['status']" in e for e in validate(good))


def test_bad_tag(good):
    good["talks"][0]["tags"] = ["Decorators", "advanced-python"]
    errs = validate(good)
    assert any("not lowercase kebab-case" in e for e in errs)
    assert any("repeats the category" in e for e in errs)


def test_tag_repeating_an_ampersand_category_is_rejected(good):
    good["talks"][0]["category"] = "Testing & Code Quality"
    good["talks"][0]["tags"] = ["testing-code-quality"]
    assert any("repeats the category" in e for e in validate(good))


def test_unsorted(good):
    good["talks"] = [talk("Zed"), talk("Alpha", url="https://www.youtube.com/watch?v=bbb")]
    assert any("not sorted" in e for e in validate(good))


def test_new_contribution_without_bookmark_is_valid(good):
    good["talks"].append(talk("Brand New Talk", url="https://www.youtube.com/watch?v=new"))
    good["talks"].sort(key=lambda e: (e["category"], e["title"].casefold()))
    assert validate(good) == []


def test_validation_does_not_mutate(good):
    before = copy.deepcopy(good)
    validate(good)
    assert good == before


def test_real_dataset_is_valid():
    assert validate(load_data()) == []


def test_default_mode_reads_no_archive(monkeypatch, capsys):
    import ingest_bookmarks

    def boom(*a, **k):
        raise AssertionError("default validation must not read the archive")

    monkeypatch.setattr(ingest_bookmarks, "load_bookmarks", boom)
    assert main([]) == 0
    assert "0 errors" in capsys.readouterr().out


# --- bookmark reconciliation (explicit) --------------------------------------


def test_reconcile_outcomes(good):
    rows, errors = reconcile(good, BOOKMARKS_FIXTURE)
    assert errors == []
    assert [r["outcome"] for r in rows] == ["talk", "resource", "excluded", "duplicate", "resource"]
    assert rows[4]["note"] == "moved to https://new.example.com/article"


def test_reconcile_missing_bookmark(good):
    good["excluded"] = [x for x in good["excluded"] if "search_query" not in x["url"]]
    rows, errors = reconcile(good, BOOKMARKS_FIXTURE)
    assert any(e.startswith("bookmark #2 ") for e in errors)
    assert rows[2]["outcome"] == "unaccounted"


def test_reconcile_accepts_entries_without_bookmark(good):
    good["resources"].append(resource("Stray", "https://stray.example.com/"))
    assert reconcile(good, BOOKMARKS_FIXTURE)[1] == []


@pytest.mark.skipif(not BOOKMARKS.exists(), reason="archive/2017 not present")
def test_real_dataset_reconciles():
    from ingest_bookmarks import load_bookmarks

    bookmarks = load_bookmarks()
    rows, errors = reconcile(load_data(), bookmarks)
    assert errors == []
    assert len(rows) == len(bookmarks)
    assert all(r["outcome"] != "unaccounted" for r in rows)


BROKEN_TALKS = "- title: A\n  url: x: y\n"  # line 2, column 9: "mapping values are not allowed here"


def broken_data_dir(tmp_path):
    (tmp_path / "talks.yaml").write_text(BROKEN_TALKS, encoding="utf-8")
    (tmp_path / "resources.yaml").write_text("[]\n", encoding="utf-8")
    (tmp_path / "excluded.yaml").write_text("[]\n", encoding="utf-8")
    return tmp_path


def test_invalid_yaml_is_reported_with_file_line_and_column(tmp_path, capsys):
    assert main([], data_dir=broken_data_dir(tmp_path)) == 1
    out = capsys.readouterr().out
    assert "ERROR: " in out and "talks.yaml:2:9: invalid YAML: mapping values are not allowed here" in out
    assert "Traceback" not in out


def test_programming_errors_are_not_reported_as_data_errors(monkeypatch):
    import validate_data

    def boom(data):
        raise TypeError("bug")

    monkeypatch.setattr(validate_data, "validate", boom)
    with pytest.raises(TypeError):
        main([])
