import discord
from discord.ext import commands, tasks

from .counter import ActivityCounter


def voice_members(guild: discord.Guild) -> int:
    """Membres (pas les bots) en vocal, hors salon AFK : chacun compte pour une minute."""
    afk = guild.afk_channel.id if guild.afk_channel else None
    channels = [*guild.voice_channels, *guild.stage_channels]

    return sum(1 for channel in channels if channel.id != afk for member in channel.members if not member.bot)


class StatsCog(commands.Cog):
    """Statistiques du serveur pour le site : messages, minutes en vocal, arrivées et départs,
    comptés par heure. Aucun contenu de message n'est gardé, seulement des nombres."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.counter = ActivityCounter()
        self.minute.start()
        self.prune.start()

    async def cog_unload(self) -> None:
        self.minute.cancel()
        self.prune.cancel()
        await self._flush()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.guild and not message.author.bot:
            self.counter.add(message.guild.id, "messages")

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if not member.bot:
            self.counter.add(member.guild.id, "joins")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        if not member.bot:
            self.counter.add(member.guild.id, "leaves")

    @tasks.loop(minutes=1)
    async def minute(self) -> None:
        for guild in self.bot.guilds:
            if count := voice_members(guild):
                self.counter.add(guild.id, "voice", count)
        await self._flush()

    @minute.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()

    @tasks.loop(hours=24)
    async def prune(self) -> None:
        await self.bot.database.prune_activity()

    @prune.before_loop
    async def _wait_ready_prune(self) -> None:
        await self.bot.wait_until_ready()

    async def _flush(self) -> None:
        rows = self.counter.take()
        if not rows:
            return
        try:
            await self.bot.database.add_activity(rows)
        except Exception as error:
            print(f"⚠️ Statistiques : écriture impossible ({error}), nouvel essai dans une minute.")
            self.counter.put_back(rows)
