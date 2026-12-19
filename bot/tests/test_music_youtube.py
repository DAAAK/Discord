import base64

import pytest
import yt_dlp

import cogs.music.cookies as cookies
import cogs.music.ytdl as ytdl

NETSCAPE = "# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSID\tabc\n"


def test_cookies_in_clear_or_base64(monkeypatch):
    monkeypatch.setenv("YOUTUBE_COOKIES", NETSCAPE)
    assert cookies._cookies_text() == NETSCAPE.strip()

    monkeypatch.setenv("YOUTUBE_COOKIES", base64.b64encode(NETSCAPE.encode()).decode())
    assert cookies._cookies_text() == NETSCAPE

    monkeypatch.setenv("YOUTUBE_COOKIES", "n'importe quoi !")
    assert cookies._cookies_text() is None

    monkeypatch.delenv("YOUTUBE_COOKIES")
    assert cookies._cookies_text() is None


def _youtube_blocked(monkeypatch):
    calls = []

    def fake_extract(query):
        calls.append(query)
        if not query.startswith("scsearch1:"):
            raise yt_dlp.utils.DownloadError("Sign in to confirm you're not a bot")
        return {"title": "Titre SC", "url": "https://sc/stream", "webpage_url": "https://soundcloud.com/x"}

    monkeypatch.setattr(ytdl, "_extract", fake_extract)
    return calls


def test_search_falls_back_to_soundcloud(monkeypatch):
    calls = _youtube_blocked(monkeypatch)
    track = ytdl.search_track("daft punk", requester_id=1)
    assert calls == ["ytsearch1:daft punk", "scsearch1:daft punk"]
    assert track.webpage_url == "https://soundcloud.com/x" and track.query == "https://soundcloud.com/x"


def test_queued_youtube_track_plays_from_soundcloud(monkeypatch):
    _youtube_blocked(monkeypatch)
    assert ytdl.extract_stream_url("https://youtube.com/watch?v=1", "Daft Punk - One More Time") == "https://sc/stream"


def test_youtube_link_without_title_reports_the_error(monkeypatch):
    _youtube_blocked(monkeypatch)
    with pytest.raises(yt_dlp.utils.DownloadError):
        ytdl.search_track("https://youtube.com/watch?v=1", requester_id=1)
