"""Paroles en direct : bon morceau sur LRCLIB, ligne chantée selon la position réelle, suivi des morceaux."""
import asyncio
from types import SimpleNamespace

from cogs.music.lyrics import live, lrclib
from cogs.music.lyrics.lrclib import Lyrics, best_match, parse_lrc, search_text
from cogs.music.lyrics.render import current_index, lyrics_embed, seconds_to_next_line
from cogs.music.models import MusicTrack

LRC = "[00:58.95] Bats les couilles de l'Himalaya\n[01:01.05] Bats les couilles, j'vise plus le sommet\n[01:03.19]\n"


def track(title="PNL - Au DD [Clip Officiel]", duration=291):
    return MusicTrack("q", title, None, None, duration, "PNL", 1)


def test_lrc_lines_and_current_line():
    lines = parse_lrc(LRC)
    assert lines[0] == (58.95, "Bats les couilles de l'Himalaya") and lines[2] == (63.19, "")
    assert current_index(lines, 10) == -1 and current_index(lines, 61.5) == 1
    assert round(seconds_to_next_line(lines, 61.5), 2) == 1.69 and seconds_to_next_line(lines, 70) is None


def test_search_text_and_the_right_version():
    assert search_text("KAARIS - VAN HALEN (Clip Officiel)", "Kaaris") == "KAARIS - VAN HALEN"
    assert search_text("Bizon", "KaarisVEVO") == "Kaaris Bizon"
    results = [
        {"artistName": "Van Halen", "duration": 205, "syncedLyrics": "[00:01.00] Jump"},  # mauvais artiste
        {"artistName": "Kaaris", "duration": 289, "syncedLyrics": "[00:01.00] a"},  # version album (trop courte)
        {"artistName": "Kaaris", "duration": 326, "plainLyrics": "texte"},  # bonne durée, mais pas synchro
        {"artistName": "Kalash Criminel & Kaaris", "duration": 327, "syncedLyrics": "[00:01.00] b"},
    ]
    assert best_match(results, "Kaaris - Zoo", "Kaaris", 327) is results[3]  # synchro + feat + bonne durée
    assert best_match(results[:1], "KAARIS - VAN HALEN", "Kaaris", 205) is None


def test_embed_shows_past_current_and_next_lines():
    lyrics = Lyrics(parse_lrc(LRC), "")
    text = lyrics_embed(track(), lyrics, 61.5).description.splitlines()
    assert text[:3] == ["-# Bats les couilles de l'Himalaya", "### Bats les couilles, j'vise plus le sommet", "♪"]
    assert "### ♪ ♪ ♪" in lyrics_embed(track(), lyrics, 3).description  # intro
    assert "Pas de paroles" in lyrics_embed(track(), None, 3).description
    assert "non synchronisées" in lyrics_embed(track(), Lyrics([], "Couplet"), 3).description


def test_live_page_follows_the_real_position_and_the_next_track(monkeypatch):
    first, second = track(), track("Kaaris - Zoo", 327)
    state = SimpleNamespace(current=first)
    voice = SimpleNamespace(source=SimpleNamespace(track=first, position=60.0))
    edits, sleeps = [], []

    async def lyrics_for(title, *_):
        return Lyrics(parse_lrc(LRC), "") if title == first.title else None

    async def sleep(seconds):
        sleeps.append(round(seconds, 2))
        if len(sleeps) == 1:  # morceau suivant : son pas encore prêt (l'ancien est toujours là)
            state.current = second
        elif len(sleeps) == 2:
            voice.source = SimpleNamespace(track=second, position=12.0)
        elif len(sleeps) == 3:
            state.current = None

    async def edit(content=None, embed=None):
        edits.append(content or embed.description.splitlines()[0])

    monkeypatch.setattr(live, "find_lyrics", lyrics_for)
    monkeypatch.setattr(live.asyncio, "sleep", sleep)
    monkeypatch.setattr(live, "IDLE_STOP", -1)
    guild = SimpleNamespace(id=1, voice_client=voice)
    asyncio.run(live.follow_lyrics(SimpleNamespace(get_state=lambda _id: state), guild,
                                   SimpleNamespace(edit_original_response=edit)))

    assert edits[0] == "### Bats les couilles de l'Himalaya"  # 60 s (+0,3 d'avance) : 1re ligne chantée
    assert sleeps[0] == 1.0  # ligne suivante dans 0,75 s : mais pas plus d'une modification par seconde
    assert edits[1:3] == ["😶 Pas de paroles trouvées pour ce morceau."] * 2  # Zoo (chargement puis lecture)
    assert sleeps[1:3] == [1.0, 5.0] and edits[-1] == "⏹️ Plus de musique en cours."
