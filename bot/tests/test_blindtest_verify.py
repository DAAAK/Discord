import asyncio

from cogs.blindtest import verify
from cogs.blindtest.catalog import ALL_TITLES, catalog_songs
from cogs.blindtest.verify import next_song, video_matches


def disney(title, english=False):
    theme = "disney anglais" if english else "disney francais"
    return next(song for song in catalog_songs(theme, "fr") if song.title == title)


def test_another_song_of_the_same_film_is_refused():
    prince = disney("Prince Ali")
    assert video_matches("ALADDIN - Prince Ali", prince, ALL_TITLES)
    assert not video_matches("ALADDIN - Je suis ton meilleur ami", prince, ALL_TITLES)
    assert not video_matches("Aladdin : Prince Ali / Je suis ton meilleur ami", prince, ALL_TITLES)


def test_film_name_that_is_also_a_song_title_is_fine():
    assert video_matches("La Belle et la Bête - C'est la Fête", disney("C'est la fête"), ALL_TITLES)
    assert video_matches("La Belle et la Bête (VF 1992) - Belle", disney("Belle"), ALL_TITLES)


def test_covers_live_and_other_language_are_refused():
    hercule = disney("De zéro en héros")
    assert video_matches("Hercule - De Zéro en Héros", hercule, ALL_TITLES)
    assert not video_matches("Hercules - Zero to Hero", hercule, ALL_TITLES)  # VF demandée
    assert not video_matches("Hercule - De Zéro en Héros (cover)", hercule, ALL_TITLES)
    assert not video_matches("Hercule - De zéro en héros LIVE", hercule, ALL_TITLES)


def test_exact_title_before_close_one(monkeypatch):
    song = next(song for song in catalog_songs("anime", "fr") if song.title == "Good Morning World!")
    videos = [{"id": "a", "title": "Dr.STONE OP Good Morning [New] World!", "duration": 200},
              {"id": "b", "title": "Dr. Stone Opening 1 Good Morning World!", "duration": 90}]

    class FakeYdl:
        def __init__(self, _options): ...
        def __enter__(self): return self
        def __exit__(self, *_): ...
        def extract_info(self, _query, download): return {"entries": videos}

    monkeypatch.setattr(verify.yt_dlp, "YoutubeDL", FakeYdl)
    assert verify.pin_video(song, ALL_TITLES) and song.url.endswith("=b") and song.duration == 90


def test_song_without_a_safe_video_is_skipped(monkeypatch):
    first, second = disney("Prince Ali"), disney("Belle")
    monkeypatch.setattr(verify, "pin_video", lambda song, _titles: song is second)
    assert asyncio.run(next_song(iter([first, second]), ALL_TITLES)) is second


def test_disney_needs_the_exact_title(monkeypatch):
    class FakeYdl:
        def __init__(self, _options): ...
        def __enter__(self): return self
        def __exit__(self, *_): ...
        def extract_info(self, _query, download): return {"entries": [{"id": "x", "title": "Vaiana - Bling-blinga", "duration": 160}]}

    monkeypatch.setattr(verify.yt_dlp, "YoutubeDL", FakeYdl)
    assert not verify.pin_video(disney("Bling-bling"), ALL_TITLES)
