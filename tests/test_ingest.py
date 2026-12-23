import pytest
from ingest_bookmarks import BOOKMARKS, canonical_url, clean_title, cross_check, duplicate_groups, load_bookmarks

needs_archive = pytest.mark.skipif(not BOOKMARKS.exists(), reason="archive/2017 not present")


@pytest.mark.parametrize(
    "raw, expected",
    [
        (
            "(1) Modern Python patterns and idioms by Alex Martelli - YouTube",
            "Modern Python patterns and idioms by Alex Martelli",
        ),
        (
            "(2) «Elegant Solutions for Everyday Python Problems» Nina Zakharenko, Venmo - YouTube",
            "«Elegant Solutions for Everyday Python Problems» Nina Zakharenko, Venmo",
        ),
        ("PyVideo.org · Clean code in Python", "Clean code in Python"),
        ("Object Oriented Programming Paradigms in Python on Vimeo", "Object Oriented Programming Paradigms in Python"),
        ("The evolution of DevOps - O'Reilly Media", "The evolution of DevOps"),
        ("The End Of Object Inheritance &amp; The Beginning", "The End Of Object Inheritance & The Beginning"),
        ("  Secrets of a   WSGI master.\n - YouTube", "Secrets of a WSGI master."),
        (
            "Mastering Team Play (#184) : Free Download & Streaming : Internet Archive",
            "Mastering Team Play (#184)",
        ),
    ],
)
def test_clean_title(raw, expected):
    assert clean_title(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        (
            "https://www.youtube.com/watch?v=DSUcbPWdjRU&list=LLexampleLikedVideos000000",
            "https://www.youtube.com/watch?v=DSUcbPWdjRU",
        ),
        (
            "https://www.youtube.com/watch?v=NfngrdLv9ZQ&index=6&list=PLexamplePlaylist0000000000000000",
            "https://www.youtube.com/watch?v=NfngrdLv9ZQ",
        ),
        ("https://www.youtube.com/watch?v=ZfKs-GDQyGs&t=200s", "https://www.youtube.com/watch?v=ZfKs-GDQyGs"),
        ("https://youtu.be/ZfKs-GDQyGs", "https://www.youtube.com/watch?v=ZfKs-GDQyGs"),
        (
            "https://www.oreilly.com/ideas/the-evolution-of-devops?imm_mid=0f5f78&cmp=em-webops-na-na-vlny17_nurture_em9_evolution_devops",
            "https://www.oreilly.com/ideas/the-evolution-of-devops",
        ),
        (
            "https://www.youtube.com/results?search_query=python+david+beazley",
            "https://www.youtube.com/results?search_query=python+david+beazley",
        ),
        ("https://example.com/a?utm_source=x&page=2", "https://example.com/a?page=2"),
        (
            "https://github.com/jhermann/awesome-python-talks#being-pythonic",
            "https://github.com/jhermann/awesome-python-talks",
        ),
        (
            "http://pyvideo.org/europython-2016/clean-code-in-python.html",
            "https://pyvideo.org/europython-2016/clean-code-in-python.html",
        ),
        (
            "http://python-3-patterns-idioms-test.readthedocs.io/en/latest/index.html",
            "https://python-3-patterns-idioms-test.readthedocs.io/en/latest/index.html",
        ),
    ],
)
def test_canonical_url(raw, expected):
    assert canonical_url(raw) == expected


@pytest.fixture(scope="module")
def records():
    return load_bookmarks()


@needs_archive
def test_all_bookmarks_extracted(records):
    assert len(records) == 56
    assert [r["index"] for r in records] == list(range(56))


@needs_archive
def test_matches_derived_file(records):
    assert cross_check(records) == []


@needs_archive
def test_spec_examples(records):
    by = {r["index"]: r for r in records}
    assert by[2]["title"] == "Modern Python patterns and idioms by Alex Martelli"
    assert "list=" not in by[3]["url"]
    assert by[15]["url"] == by[29]["url"]
    assert by[6]["url"] == by[7]["url"]
    assert "imm_mid" not in by[30]["url"] and "cmp" not in by[30]["url"]
    assert "search_query=" in by[0]["url"]


@needs_archive
def test_exact_duplicate_groups(records):
    assert sorted(duplicate_groups(records).values()) == [[6, 7], [15, 29]]
