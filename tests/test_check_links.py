import sys
import types

import check_links
import pytest
from check_links import (
    classify_http,
    classify_youtube_oembed,
    classify_ytdlp_error,
    same_resource,
)


@pytest.mark.parametrize(
    "codes, redirected, body, expected",
    [
        ([200], False, "<html>ok</html>", "available"),
        ([200], True, "<html>ok</html>", "redirected"),
        ([403], False, "", "restricted"),
        ([401], False, "", "restricted"),
        ([429, 429], False, "", "temporarily_unavailable"),
        ([503, 503], False, "", "temporarily_unavailable"),
        ([404, 404], False, "", "removed"),
        ([410, 404], False, "", "removed"),
        ([404], False, "", "unverified"),  # one 404 is not proof
        ([404, 200], False, "", "available"),
        ([0, 0], False, "", "unverified"),
        ([200], False, "<title>Just a moment...</title>", "restricted"),
        ([200], False, '{"features":["octocaptcha_origin_optimization"]}', "available"),  # GitHub page mentioning captcha
        ([], False, "", "unverified"),
    ],
)
def test_classify_http(codes, redirected, body, expected):
    assert classify_http(codes, redirected, body) == expected


@pytest.mark.parametrize(
    "message, expected",
    [
        ("ERROR: [youtube] abc: Private video. Sign in if you've been granted access", "private"),
        ("ERROR: [youtube] abc: Video unavailable", "removed"),
        ("ERROR: [youtube] abc: This video is unavailable", "removed"),
        ("ERROR: [youtube] abc: Video unavailable. This video has been removed by the uploader", "removed"),
        ("ERROR: [youtube] abc: Sign in to confirm you're not a bot", "unverified"),
        ("ERROR: HTTP Error 429: Too Many Requests", "temporarily_unavailable"),
        ("ERROR: [youtube] abc: Sign in to confirm your age", "restricted"),
        ("ERROR: something unexpected", "unverified"),
    ],
)
def test_classify_ytdlp_error(message, expected):
    assert classify_ytdlp_error(message) == expected


@pytest.mark.parametrize(
    "code, expected",
    [(200, "available"), (401, "restricted"), (403, "restricted"), (404, "unverified"), (429, "temporarily_unavailable")],
)
def test_classify_youtube_oembed(code, expected):
    assert classify_youtube_oembed(code) == expected


def test_blocking_never_means_removed():
    for codes in ([403, 403], [429, 429], [401], [451], [0, 0]):
        assert classify_http(codes) != "removed"


def test_same_resource():
    assert same_resource("http://pyvideo.org/a/b.html", "https://pyvideo.org/a/b.html")
    assert same_resource("https://example.com/x/", "https://www.example.com/x")
    assert not same_resource("https://pyvideo.org/a/b.html", "https://pyvideo.org/a/c.html")


# --- mocked network: check(), check_generic(), check_youtube(), collect_urls() ------------


@pytest.fixture
def fake_net(monkeypatch):
    """Replace HTTP with a scripted responder: {url: [(status, final_url, body), ...]}."""
    script: dict[str, list] = {}
    calls: list[str] = []

    def fake_get(url):
        calls.append(url)
        responses = script[url]
        return responses.pop(0) if len(responses) > 1 else responses[0]

    monkeypatch.setattr(check_links, "_get", fake_get)
    monkeypatch.setattr(check_links, "_throttle", lambda url: None)
    monkeypatch.setattr(check_links.time, "sleep", lambda s: None)
    return script, calls


def install_fake_ytdlp(monkeypatch, info=None, error=None):
    class FakeYDL:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download=False):
            if error:
                raise Exception(error)
            return info

    monkeypatch.setitem(sys.modules, "yt_dlp", types.SimpleNamespace(YoutubeDL=FakeYDL))


def test_generic_404_twice_is_removed(fake_net):
    script, calls = fake_net
    script["https://gone.example.com/x"] = [(404, "https://gone.example.com/x", "")]
    assert check_links.check("https://gone.example.com/x")["status"] == "removed"
    assert len(calls) == 2


def test_generic_403_is_restricted_without_retry(fake_net):
    script, calls = fake_net
    script["https://blocked.example.com/"] = [(403, "https://blocked.example.com/", "")]
    assert check_links.check("https://blocked.example.com/")["status"] == "restricted"
    assert len(calls) == 1


def test_generic_429_is_temporarily_unavailable(fake_net):
    script, _ = fake_net
    script["https://busy.example.com/"] = [(429, "https://busy.example.com/", "")]
    assert check_links.check("https://busy.example.com/")["status"] == "temporarily_unavailable"


def test_generic_redirect(fake_net):
    script, _ = fake_net
    script["https://old.example.com/a"] = [(200, "https://new.example.com/b", "<html>ok</html>")]
    result = check_links.check("https://old.example.com/a")
    assert result["status"] == "redirected"
    assert result["final_url"] == "https://new.example.com/b"


def test_youtube_available_with_metadata(fake_net, monkeypatch):
    install_fake_ytdlp(monkeypatch, info={"title": "T", "channel": "C", "duration": 60, "availability": "public"})
    result = check_links.check("https://www.youtube.com/watch?v=abc")
    assert result["status"] == "available"
    assert result["metadata"]["duration"] == 60


def test_youtube_private(fake_net, monkeypatch):
    install_fake_ytdlp(monkeypatch, error="ERROR: [youtube] abc: Private video. Sign in if you've been granted access")
    assert check_links.check("https://www.youtube.com/watch?v=abc")["status"] == "private"


def test_youtube_bot_check_falls_back_to_oembed(fake_net, monkeypatch):
    script, calls = fake_net
    install_fake_ytdlp(monkeypatch, error="ERROR: [youtube] abc: Sign in to confirm you're not a bot")
    script["https://www.youtube.com/oembed?format=json&url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3Dabc"] = [
        (200, "", '{"title": "T", "author_name": "C", "author_url": "u"}')
    ]
    result = check_links.check("https://www.youtube.com/watch?v=abc")
    assert result["status"] == "available"
    assert any("oembed" in c for c in calls)


def test_youtube_removed_needs_oembed_404(fake_net, monkeypatch):
    script, _ = fake_net
    install_fake_ytdlp(monkeypatch, error="ERROR: [youtube] abc: This video is unavailable")
    oembed = "https://www.youtube.com/oembed?format=json&url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3Dabc"
    script[oembed] = [(404, "", "")]
    assert check_links.check("https://www.youtube.com/watch?v=abc")["status"] == "removed"
    script[oembed] = [(200, "", "{}")]
    assert check_links.check("https://www.youtube.com/watch?v=abc")["status"] == "unverified"


def test_default_inputs_are_exactly_data_urls():
    from validate_data import load_data

    data = load_data()
    expected = set()
    for t in data["talks"]:
        expected |= {t["url"], *t["alternative_urls"]}
    expected |= {r["url"] for r in data["resources"]}
    expected |= {x["url"] for x in data["excluded"]} | {x["replaced_by"] for x in data["excluded"] if x["replaced_by"]}
    urls = check_links.collect_urls()
    assert set(urls) == expected
    assert len(urls) == len(set(urls))
