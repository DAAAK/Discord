"""Module Quêtes : 3 quêtes du jour et 3 de la semaine qui rapportent pièces et XP (réglages sur le site).
Ce cog compte les messages et les minutes en vocal ; les jeux, le gacha et l'économie appellent eux-mêmes
services.quests.track. /quetes montre l'avancée."""
import time

import discord
from discord.ext import commands, tasks

from services.quests import track

from .command import QuestsCommand

MESSAGE_COOLDOWN = 15  # s : un message compte au plus toutes les 15 s par membre (pas de spam)
VOICE_STEP = 5  # minutes : le vocal est compté par tranches de 5 minutes


def voice_listeners(guild: discord.Guild) -> list[tuple[discord.Member, discord.abc.Messageable]]:
    """(membre, son salon vocal) : pas les bots, pas le salon AFK, pas ceux qui se sont mis en sourdine."""
    afk = guild.afk_channel.id if guild.afk_channel else None
    return [(member, channel) for channel in [*guild.voice_channels, *guild.stage_channels] if channel.id != afk
            for member in channel.members
            if not member.bot and not (member.voice and (member.voice.self_deaf or member.voice.deaf))]


class QuestsCog(QuestsCommand, commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.last_message: dict[tuple[int, int], float] = {}
        self.voice.start()
        self.prune.start()

    async def cog_unload(self) -> None:
        self.voice.cancel()
        self.prune.cancel()

    @commands.Cog.listener("on_message")
    async def _count_message(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot:
            return
        key, now = (message.guild.id, message.author.id), time.monotonic()
        if now - self.last_message.get(key, 0) < MESSAGE_COOLDOWN:
            return
        self.last_message[key] = now
        await track(self.bot, message.guild.id, message.author.id, "messages", 1, message.channel)

    @tasks.loop(minutes=VOICE_STEP)
    async def voice(self) -> None:
        for guild in self.bot.guilds:
            if not await self.bot.guild_settings.is_enabled(guild.id, "quests"):
                continue
            for member, channel in voice_listeners(guild):
                await track(self.bot, guild.id, member.id, "voice", VOICE_STEP, channel)

    @tasks.loop(hours=24)
    async def prune(self) -> None:
        await self.bot.database.prune_quests()
        self.last_message.clear()

    @voice.before_loop
    @prune.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()
