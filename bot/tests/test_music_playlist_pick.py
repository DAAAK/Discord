"""Bouton ➕ du lecteur : le menu de ses playlists, « Nouvelle playlist », pas de doublon."""
import asyncio
from types import SimpleNamespace

from cogs.music.views import playlist_pick
from cogs.music.views.playlist_pick import NEW, Song, add_song, playlist_options

SONG = Song("Kaaris - Zoo", "https://youtu.be/zoo", "Kaaris", 200, None)


class FakeDB:
    def __init__(self, tracks=()):
        self.tracks, self.added, self.created = list(tracks), [], []

    async def get_playlist_tracks(self, _playlist_id):
        return [{"url": url} for url in self.tracks]

    async def add_playlist_track(self, playlist_id, title, url, *_rest):
        self.added.append((playlist_id, title, url))

    async def create_playlist(self, guild_id, user_id, name):
        if name.lower() == "rap fr":
            return False  # déjà prise sur le serveur
        self.created.append(name)
        return True

    async def get_playlist(self, _guild_id, _user_id, name):
        return {"id": 9, "name": name}


def test_menu_lists_his_playlists_then_new():
    rows = [{"id": 1, "name": "Rap FR", "trackcount": 12}, {"id": 2, "name": "Chill", "trackcount": 0}]
    options = playlist_options(rows)
    assert [(o.label, o.value) for o in options] == [("Rap FR", "1"), ("Chill", "2"), ("Nouvelle playlist…", NEW)]
    assert options[0].description == "12 son(s)"
    assert len(playlist_options([{"id": n, "name": str(n), "trackcount": 0} for n in range(40)])) == 25  # limite Discord


def test_song_is_added_once():
    db = FakeDB()
    assert asyncio.run(add_song(db, 1, "Rap FR", SONG)) == "✅ **Kaaris - Zoo** ajouté à **Rap FR**."
    assert db.added == [(1, "Kaaris - Zoo", "https://youtu.be/zoo")]
    db = FakeDB(["https://youtu.be/zoo"])
    assert "déjà dans" in asyncio.run(add_song(db, 1, "Rap FR", SONG)) and db.added == []


def test_new_playlist_is_created_with_the_song_or_refused_if_the_name_is_taken():
    edits = []

    async def edit_message(**kwargs):
        edits.append(kwargs)

    def submit(name):
        db = FakeDB()
        modal = playlist_pick.NewPlaylistModal(db, SONG)
        modal.name._value = name
        interaction = SimpleNamespace(guild=SimpleNamespace(id=1), user=SimpleNamespace(id=42),
                                      response=SimpleNamespace(edit_message=edit_message))
        asyncio.run(modal.on_submit(interaction))
        return db

    db = submit("  Sons du soir ")
    assert db.created == ["Sons du soir"] and db.added == [(9, "Kaaris - Zoo", "https://youtu.be/zoo")]
    assert edits[-1]["content"].startswith("🎶 Playlist **Sons du soir** créée.") and edits[-1]["view"] is None

    db = submit("Rap FR")
    assert db.added == [] and "existe déjà" in edits[-1]["content"]
