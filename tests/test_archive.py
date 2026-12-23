"""Sanitisation invariants for the 2017 archive. Skipped when the archive is absent."""

import re

import pytest
from ingest_bookmarks import BOOKMARKS, EXTRACTED, cross_check, load_bookmarks

pytestmark = pytest.mark.skipif(not BOOKMARKS.exists(), reason="archive/2017 not present")

FORBIDDEN = {
    "personal playlist": r"[?&]list=",
    "playlist position": r"[?&]index=",
    "playback position": r"[?&]t=\d",
    "bookmark timestamp": r"ADD_DATE",
    "favicon data": r"ICON=",
    "campaign tracking": r"[?&](imm_mid|cmp|utm_[a-z]+)=",
}


@pytest.mark.parametrize("path", [BOOKMARKS, EXTRACTED], ids=lambda p: p.name)
@pytest.mark.parametrize("label", sorted(FORBIDDEN))
def test_no_personal_metadata(path, label):
    assert not re.search(FORBIDDEN[label], path.read_text(encoding="utf-8")), f"{label} found in {path.name}"


def test_archive_is_complete_and_consistent():
    records = load_bookmarks()
    assert len(records) > 0
    assert [r["index"] for r in records] == list(range(len(records)))
    assert cross_check(records) == []
    assert all(r["raw_title"].strip() and r["raw_url"].startswith(("http://", "https://")) for r in records)
