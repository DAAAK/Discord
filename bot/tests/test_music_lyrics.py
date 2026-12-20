"""Paroles en direct : bon morceau sur LRCLIB, ligne chantée selon la position réelle, suivi des morceaux."""
import asyncio
from types import SimpleNamespace

from cogs.music.lyrics import live, lrclib
from cogs.music.lyrics import page as page_module
from cogs.music.lyrics.lrclib import Lyrics, best_match, parse_lrc, search_text
from cogs.music.lyrics.page import LyricsPage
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


class Page:
    """Page de paroles sans Discord : enregistre les attentes au lieu d'attendre."""

    def __init__(self, on_pause, offset=0.0):
        self.offset, self.on_pause, self.stopped = offset, on_pause, False
        self.starts, self.sent_position = [], None

    def heard(self, sent):
        return LyricsPage.heard(self, sent)

    async def pause(self, seconds):
        self.on_pause(round(seconds, 2))

    def stop(self):
        self.stopped = True


def run_live(monkeypatch, state, voice, on_pause, offset=0.0):
    edits = []

    async def lyrics_for(title, *_):
        return Lyrics(parse_lrc(LRC), "") if title.startswith("PNL") else None

    async def edit(content=None, embed=None, view=None):
        edits.append(content or embed.description.splitlines()[0])
    monkeypatch.setattr(live, "find_lyrics", lyrics_for)
    monkeypatch.setattr(live, "IDLE_STOP", -1)
    page = Page(on_pause, offset)
    asyncio.run(live.follow_lyrics(SimpleNamespace(get_state=lambda _id: state), SimpleNamespace(id=1, voice_client=voice),
                                   SimpleNamespace(edit_original_response=edit), page))
    assert page.stopped
    return edits


def test_live_page_follows_the_heard_position_and_the_next_track(monkeypatch):
    first, second = track(), track("Kaaris - Zoo", 327)
    state = SimpleNamespace(current=first)
    voice = SimpleNamespace(source=SimpleNamespace(track=first, position=61.2))
    pauses = []

    def on_pause(seconds):
        pauses.append(seconds)
        if len(pauses) == 1:  # morceau suivant : son pas encore prêt (l'ancien est toujours là)
            state.current = second
        elif len(pauses) == 2:
            voice.source = SimpleNamespace(track=second, position=12.0)
        elif len(pauses) == 3:
            state.current = None

    edits = run_live(monkeypatch, state, voice, on_pause)
    # 61,2 s envoyées = 60,7 s entendues : la 2e ligne (61,05 s) n'est pas encore chantée
    assert edits[0] == "### Bats les couilles de l'Himalaya" and page_module.AUDIO_DELAY == 0.5
    assert pauses[0] == 1.0  # ligne suivante dans 0,35 s : mais pas plus d'une modification par seconde
    assert edits[1:3] == ["😶 Pas de paroles trouvées pour ce morceau."] * 2  # Zoo (chargement puis lecture)
    assert pauses[1:3] == [1.0, 5.0] and edits[-1] == "⏹️ Plus de musique en cours."


def test_offset_moves_the_lyrics_and_is_remembered(monkeypatch):
    state = SimpleNamespace(current=track())
    voice = SimpleNamespace(source=SimpleNamespace(track=state.current, position=61.2))

    def on_pause(_seconds):
        state.current = None
    edits = run_live(monkeypatch, state, voice, on_pause, offset=1.0)  # « paroles trop tard » x2
    assert edits[0] == "-# Bats les couilles de l'Himalaya"  # 61,7 s : la 2e ligne est chantée

    async def scenario():
        clicks = SimpleNamespace(response=SimpleNamespace(defer=_noop))
        page = LyricsPage(1, 2)
        await page.delay.callback(clicks)
        assert page.offset == -0.5 and page.nudge.is_set()
        assert LyricsPage(1, 2).offset == -0.5 and LyricsPage(1, 3).offset == 0.0  # retenu par membre
    asyncio.run(scenario())


async def _noop(*_args, **_kwargs):
    pass


def test_quick_clicks_keep_the_open_page(monkeypatch):
    from cogs.music.views.player import lyrics as button_module
    from cogs.music.views.player import MusicPlayerView
    from cogs.music.player.state import GuildMusicState

    async def scenario():
        started, replies = [], []

        async def follow(*_args):
            started.append(1)
            await asyncio.sleep(3600)
        monkeypatch.setattr(button_module, "follow_lyrics", follow)
        state = GuildMusicState()
        state.current = track()
        view = MusicPlayerView(SimpleNamespace(get_state=lambda _id: state), 1)

        async def send_message(text, **_):
            replies.append(text)

        def click():
            return SimpleNamespace(guild=SimpleNamespace(id=1), user=SimpleNamespace(id=9),
                                   response=SimpleNamespace(defer=_noop, send_message=send_message))
        for _ in range(4):  # 4 clics d'affilée
            await view.lyrics.callback(click())
            await asyncio.sleep(0)
        assert started == [1] and replies == ["🎤 Ta page de paroles est déjà ouverte."] * 3
        button_module._pages[(1, 9)][1].cancel()
    asyncio.run(scenario())


def test_track_end_logs_say_skip_or_cut_stream(capsys):
    from cogs.music.player.after import AfterPlayingMixin
    from cogs.music.formatting import format_duration
    from cogs.music.player.state import GuildMusicState

    state = GuildMusicState()
    state.current = track()
    cog = AfterPlayingMixin()
    cog.get_state, cog.format_duration = (lambda _id: state), format_duration
    guild = SimpleNamespace(id=1, voice_client=SimpleNamespace(source=SimpleNamespace(position=83.0)))

    cog.log_track_end(guild, None)
    assert "coupé à 1:23 sur 4:51 sans skip" in capsys.readouterr().out
    state.skip_requested = True
    cog.log_track_end(guild, None)
    assert "Skip de « PNL - Au DD [Clip Officiel] » à 1:23" in capsys.readouterr().out and not state.skip_requested
    guild.voice_client.source.position = 288.0  # fin normale : rien à signaler
    cog.log_track_end(guild, None)
    assert capsys.readouterr().out == ""


def test_sync_snaps_to_the_line_the_member_just_heard():
    async def scenario():
        page = LyricsPage(5, 6)
        page.starts = [start for start, _ in parse_lrc(LRC)]  # 58,95 / 61,05 / 63,19
        # Le membre entend « Bats les couilles, j'vise plus le sommet » (61,05 s) et clique : le bot a alors
        # envoyé 62,6 s de son (1,2 s de délai chez lui + 0,35 s de réflexe)
        page.sent_position = lambda: 62.6
        await page.sync.callback(SimpleNamespace(response=SimpleNamespace(defer=_noop)))
        assert page.offset == -0.7 and page.nudge.is_set()
        assert round(page.heard(62.6 - page_module.REACTION), 2) == 61.05  # la ligne tombe pile
        assert LyricsPage(5, 6).offset == -0.7  # retenu pour ses prochaines pages

        replies = []

        async def send_message(text, **_):
            replies.append(text)
        page.starts = []  # pas de paroles synchronisées : rien à caler
        await page.sync.callback(SimpleNamespace(response=SimpleNamespace(send_message=send_message)))
        page.starts, page.sent_position = [10.0, 40.0], lambda: 25.9  # clic au milieu d'un long blanc
        await page.sync.callback(SimpleNamespace(response=SimpleNamespace(send_message=send_message)))
        assert "Pas de paroles" in replies[0] and "pile" in replies[1] and page.offset == -0.7
    asyncio.run(scenario())
