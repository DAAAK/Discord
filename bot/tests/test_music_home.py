"""Lecteur permanent : retrouvé après un redémarrage (sans doublon), il reste après /leave."""
import asyncio
from types import SimpleNamespace

import discord

from cogs.music.embeds.player import PlayerEmbedMixin
from cogs.music.formatting import format_duration
from cogs.music.player.home import PlayerHomeMixin
from cogs.music.player.message import PlayerMessageMixin
from cogs.music.player.state import GuildMusicState

BOT_ID = 99


def message(author, custom_id=None):
    async def edit(**kwargs):
        sent.edits.append(kwargs["embed"].description)

    async def delete():
        sent.deleted = True
    rows = [SimpleNamespace(children=[SimpleNamespace(custom_id=custom_id)])] if custom_id else []
    sent = SimpleNamespace(author=SimpleNamespace(id=author), components=rows, edits=[], deleted=False,
                           edit=edit, delete=delete)
    return sent


class Channel(discord.TextChannel):
    def __init__(self, channel_id, history):
        self.id, self.messages, self.sent = channel_id, history, []

    def history(self, limit):
        async def iterate():
            for item in self.messages[:limit]:
                yield item
        return iterate()

    async def send(self, **kwargs):
        new = message(BOT_ID, "music:stop")
        new.channel = self
        self.sent.append(new)
        return new


class Cog(PlayerHomeMixin, PlayerMessageMixin, PlayerEmbedMixin):
    format_duration = staticmethod(format_duration)

    def __init__(self, channel_id, enabled=True):
        async def is_enabled(_guild, _module):
            return enabled

        async def channel_for(_guild, _module):
            return channel_id
        self.bot = SimpleNamespace(user=SimpleNamespace(id=BOT_ID),
                                   guild_settings=SimpleNamespace(is_enabled=is_enabled, channel_for=channel_for))
        self.state = GuildMusicState()

    def get_state(self, _guild_id):
        return self.state


def test_player_is_found_again_after_a_restart_without_duplicates():
    async def scenario():
        newest, other, older = message(BOT_ID, "music:stop"), message(5), message(BOT_ID, "music:skip")
        channel = Channel(10, [newest, other, older])
        for item in channel.messages:
            item.channel = channel
        guild = SimpleNamespace(id=1, get_channel=lambda channel_id: channel if channel_id == 10 else None)
        cog = Cog(10)

        await cog.setup_player_home(guild)
        assert cog.state.player_message is newest and newest.edits == ["Aucune musique en cours."]
        assert older.deleted and not other.deleted and channel.sent == []  # doublon supprimé, rien de recréé

        await cog.close_player(guild)  # /leave : l'embed reste, au repos
        assert not newest.deleted and len(newest.edits) == 2 and cog.state.text_channel_id == 10
    asyncio.run(scenario())


def test_player_is_created_once_then_edited():
    async def scenario():
        channel = Channel(10, [])
        guild = SimpleNamespace(id=1, get_channel=lambda channel_id: channel if channel_id == 10 else None)
        cog = Cog(10)
        await cog.setup_player_home(guild)
        await cog.update_player_message(guild)
        assert len(channel.sent) == 1 and channel.sent[0].edits == ["Aucune musique en cours."]
    asyncio.run(scenario())


def test_without_music_channel_leave_deletes_the_player_as_before():
    async def scenario():
        channel = Channel(20, [])
        guild = SimpleNamespace(id=1, get_channel=lambda channel_id: channel if channel_id == 20 else None)
        cog = Cog(None)
        await cog.setup_player_home(guild)
        assert channel.sent == []  # pas de salon musique : pas d'embed permanent

        cog.state.text_channel_id = 20  # /play lancé dans ce salon
        await cog.update_player_message(guild)
        await cog.close_player(guild)
        assert channel.sent[0].deleted and cog.state.player_message is None
    asyncio.run(scenario())
