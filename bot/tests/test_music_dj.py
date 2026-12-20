"""DJ strict : l'artiste de référence, ses feats ou des artistes proches ; pas de dérive, pas de doublon."""
import asyncio
import random

from cogs.music.dj import deezer, picker
from cogs.music.dj.matching import artist_in, guess_artist, same_song, song_key
from cogs.music.models import MusicTrack

KAARIS, BOOBA = {"id": 1, "name": "Kaaris"}, {"id": 2, "name": "Booba"}


def song(artist, title, *feats):
    return {"title": title, "artist": artist, "contributors": [artist, *({"name": f} for f in feats)], "album": {}}


def seed(title="KAARIS - VAN HALEN (Clip Officiel)", uploader="KaarisVEVO"):
    return MusicTrack(query="x", title=title, webpage_url=None, thumbnail=None, duration=None, uploader=uploader,
                      requester_id=1)


def fake_deezer(monkeypatch):
    calls = []

    async def get(path, **_params):
        calls.append(path)
        return {
            "search/track": [{"artist": {"id": 9, "name": "Van Halen"}}, {"artist": KAARIS}],
            "artist/1/top": [song(KAARIS, "Van Halen"), song(KAARIS, "Zoo"), song(KAARIS, "Zoo (Remix)"),
                             song(KAARIS, "Arrêt du cœur", "Kalash Criminel")],
            "artist/1/related": [BOOBA],
            "artist/2/top": [song(BOOBA, "Saga")],
        }.get(path, [])
    monkeypatch.setattr(deezer, "_get", get)
    return calls


def test_titles_and_artists_are_compared_without_decoration():
    assert song_key("KAARIS - VAN HALEN (Clip Officiel)") == song_key("Kaaris - Van Halen") == "kaaris van halen"
    assert song_key("Kalash Criminel - Arrêt du cœur feat. Kaaris") == "kalash criminel arret du coeur"
    assert same_song("kaaris zoo", "zoo") and not same_song("kaaris zoom", "zoo")
    assert artist_in("Kaaris", "Bizon", "KaarisVEVO") and not artist_in("SCH", "Schéma", "Rap FR")
    assert guess_artist("PNL - Au DD [Clip Officiel]", "x") == "PNL" and guess_artist("Bizon", "Kaaris - Topic") == "Kaaris"


def test_the_artist_must_be_named_on_the_video(monkeypatch):
    fake_deezer(monkeypatch)
    # « Van Halen » (le groupe) est le 1er résultat Deezer, mais la vidéo est de Kaaris
    assert asyncio.run(deezer.find_artist("KAARIS - VAN HALEN (Clip Officiel)", "KaarisVEVO")) == KAARIS
    assert asyncio.run(deezer.find_artist("Musique relaxante 10h", "Relax")) is None


def test_dj_picks_only_the_artist_his_feats_or_close_artists(monkeypatch):
    fake_deezer(monkeypatch)
    picks = set()
    for number in range(30):
        track = asyncio.run(picker.pick_dj_track(seed(), ["kaaris zoo"], 7, random.Random(number)))
        picks.add(track.title)
        assert track.is_dj_track and track.query == f"ytsearch1:{track.title}" and track.requester_id == 7
    # ni le morceau de référence, ni « Zoo » déjà joué (ni son remix)
    assert picks == {"Kaaris - Arrêt du cœur", "Booba - Saga"}


def test_unknown_artist_means_no_pick_rather_than_a_random_song(monkeypatch):
    fake_deezer(monkeypatch)
    assert asyncio.run(picker.pick_dj_track(seed("Musique relaxante 10h", "Relax"), [], 7)) is None
