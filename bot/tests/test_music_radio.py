"""/play radio: et /play favoris : l'artiste tapé, son premier son, la référence du DJ."""
import asyncio
import random

from cogs.music.commands.favorites import is_favorites
from cogs.music.dj import deezer, radio

KAARIS, KAARIS_TRIBUTE = {"id": 1, "name": "Kaaris"}, {"id": 5, "name": "Kaaris Tribute"}


def fake_deezer(monkeypatch, artists):
    async def get(path, **_params):
        return {
            "search/artist": artists,
            "artist/1/top": [{"title": "Zoo", "artist": KAARIS, "contributors": [KAARIS], "album": {}, "duration": 200},
                             {"title": "Feat", "artist": {"id": 3, "name": "Autre"}, "album": {}}],
            "artist/5/top": [],
        }.get(path, [])
    monkeypatch.setattr(deezer, "_get", get)


def test_radio_starts_on_the_exact_artist_with_one_of_his_own_songs(monkeypatch):
    fake_deezer(monkeypatch, [KAARIS_TRIBUTE, KAARIS])
    artist, first = asyncio.run(radio.radio_start("kaaris", 7, random.Random(1)))
    assert artist == KAARIS
    assert first.title == "Kaaris - Zoo" and first.query == "ytsearch1:Kaaris - Zoo"
    # Pas « choisi par le DJ » : il devient la référence que le DJ suit ensuite
    assert first.is_dj_track is False and first.dj_seed_title is None and first.requester_id == 7


def test_unknown_artist_or_no_song_gives_nothing(monkeypatch):
    fake_deezer(monkeypatch, [])
    assert asyncio.run(radio.radio_start("zzzz", 7)) is None
    fake_deezer(monkeypatch, [KAARIS_TRIBUTE])
    assert asyncio.run(radio.radio_start("Kaaris Tribute", 7)) is None


def test_artist_suggestions_list_deezer_names(monkeypatch):
    fake_deezer(monkeypatch, [KAARIS, KAARIS_TRIBUTE])
    choices = asyncio.run(radio.artist_suggestions(None, "kaa"))
    assert [choice.value for choice in choices] == ["Kaaris", "Kaaris Tribute"]
    assert asyncio.run(radio.artist_suggestions(None, "k")) == []


def test_play_favoris_means_the_server_favorites():
    assert all(map(is_favorites, ["favoris", "  Favoris ", "❤️", "Favoris du serveur"]))
    assert not is_favorites("favoris kaaris")


def test_locked_artist_only_plays_his_songs_and_replays_when_all_were_heard(monkeypatch):
    from cogs.music.dj import picker
    from cogs.music.models import MusicTrack

    zoo = {"title": "Zoo", "artist": KAARIS, "contributors": [KAARIS], "album": {}}
    feat = {"title": "Arrêt du cœur", "artist": {"id": 4, "name": "Kalash Criminel"},
            "contributors": [{"name": "Kalash Criminel"}, KAARIS], "album": {}}
    calls = []

    async def get(path, **_params):
        calls.append(path)
        return {"artist/1/top": [zoo, feat]}.get(path, [])
    monkeypatch.setattr(deezer, "_get", get)
    # La référence a changé (un /play manuel de Booba) : l'artiste verrouillé reste Kaaris
    seed = MusicTrack(query="x", title="Booba - Saga", webpage_url=None, thumbnail=None, duration=None,
                      uploader="Booba", requester_id=1)

    picks = {asyncio.run(picker.pick_dj_track(seed, [], 7, random.Random(n), artist=KAARIS)).title for n in range(20)}
    assert picks == {"Kaaris - Zoo", "Kalash Criminel - Arrêt du cœur"}  # lui et ses feats, jamais d'artiste proche
    assert "artist/1/related" not in calls and "search/track" not in calls

    heard = ["kaaris zoo", "kalash criminel arret du coeur"]
    assert asyncio.run(picker.pick_dj_track(seed, heard, 7, artist=KAARIS)) is not None  # rejoue plutôt que s'arrêter
