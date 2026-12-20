"""Bouton Historique du lecteur : morceaux lancés (qui, quand, lien), en pages ; une panne de base ne coupe pas la musique."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import discord

from cogs.music.player.history import HistoryRecordMixin
from cogs.music.player.state import GuildMusicState
from cogs.music.views.player import MusicPlayerView
from cogs.music.models import MusicTrack
from cogs.music.views.history import HistoryView, history_embed, page_count

PLAYED = datetime(2026, 12, 20, 14, 0, tzinfo=timezone.utc)


def entry(number, dj=False):
    return {"title": f"Kaaris - Son [{number}]", "url": f"https://youtu.be/{number}", "artist": "Kaaris",
            "duration": 200, "requesterid": 42, "isdj": dj, "playedat": PLAYED}


def test_history_lines_show_link_duration_requester_and_dj():
    embed = history_embed([entry(1), entry(2, dj=True)])
    first, second = embed.description.split("\n`2.`")
    assert "[Kaaris - Son (1)](<https://youtu.be/1>)" in first and "`3:20`" in first and "<@42>" in first
    assert f"<t:{int(PLAYED.timestamp())}:R>" in first and "🎧 DJ" in second and "<@42>" not in second
    assert "Aucune musique" in history_embed([]).description


def test_history_pages():
    entries = [entry(number) for number in range(25)]
    assert page_count(entries) == 3 and page_count([]) == 1
    assert history_embed(entries, 2).description.startswith("`21.`") and "page 3/3" in history_embed(entries, 2).footer.text

    async def scenario():
        view = HistoryView(1, entries)
        assert view.previous.disabled and not view.next.disabled
        view.page = 2
        view._refresh()
        assert view.next.disabled
    asyncio.run(scenario())


def test_played_tracks_are_recorded_and_a_database_error_is_harmless():
    saved = []

    async def add(*args):
        saved.append(args)
    cog = HistoryRecordMixin()
    cog.bot = SimpleNamespace(database=SimpleNamespace(add_music_history=add))
    track = MusicTrack("q", "Kaaris - Zoo", "https://youtu.be/x", None, 327, "Kaaris", 42, is_dj_track=True)
    asyncio.run(cog.record_history(SimpleNamespace(id=1), track))
    assert saved == [(1, "Kaaris - Zoo", "https://youtu.be/x", "Kaaris", 327, 42, True)]

    async def broken(*_args):
        raise OSError("base injoignable")
    cog.bot.database.add_music_history = broken
    asyncio.run(cog.record_history(SimpleNamespace(id=1), track))  # ne lève rien


def test_history_button_is_under_the_player_and_open_to_everyone():
    async def scenario():
        shown = []

        async def get_history(guild_id, limit):
            return [entry(number) for number in range(12)]

        async def send_message(**kwargs):
            shown.append(kwargs)
        cog = SimpleNamespace(get_state=lambda _guild: GuildMusicState(),
                              bot=SimpleNamespace(database=SimpleNamespace(get_music_history=get_history)))
        view = MusicPlayerView(cog, 1)
        assert view.children[-1].custom_id == "music:history"

        # pas dans le vocal (le bot n'y est même pas) : l'historique s'ouvre quand même
        member = discord.Member.__new__(discord.Member)
        click = SimpleNamespace(guild=SimpleNamespace(voice_client=None), user=member, data={"custom_id": "music:history"},
                                response=SimpleNamespace(send_message=send_message))
        assert await view.interaction_check(click)
        click.user = SimpleNamespace(id=5)
        await view.history.callback(click)
        assert shown[0]["ephemeral"] and isinstance(shown[0]["view"], HistoryView)
        assert shown[0]["embed"].description.startswith("`1.`")
    asyncio.run(scenario())
