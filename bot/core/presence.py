from datetime import datetime

import discord
from discord.ext import commands, tasks

from utils.clock import PARIS

NIGHT_HOURS = range(1, 8)  # de 1 h à 8 h (heure de Paris), le bot « dort »


def _now_playing(bot: commands.Bot) -> str | None:
    """Titre en cours de lecture sur un des serveurs, s'il y en a un."""
    music = bot.get_cog("MusicCog")

    for guild_id, state in getattr(music, "states", {}).items():
        guild = bot.get_guild(guild_id)
        voice = guild.voice_client if guild else None

        if state.current is not None and voice is not None and voice.is_playing():
            return state.current.title

    return None


def _members(bot: commands.Bot) -> int:
    return sum(guild.member_count or 0 for guild in bot.guilds)


class LivePresence:
    """Statut du bot qui change : musique en cours, membres surveillés, nuit…"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.current: tuple | None = None
        self.ticks = 0

    def _idle_text(self) -> str:
        """Phrase du moment ; elle change toutes les 2 minutes (4 tours de 30 s)."""
        guilds = len(self.bot.guilds)
        texts = [
            f"Surveille {_members(self.bot)} cowboys",
            f"Garde {guilds} saloon{'s' if guilds > 1 else ''}",
            "Tape /aide (ou /help) pour voir mes commandes",
        ]
        return texts[(self.ticks // 4) % len(texts)]

    def start(self) -> None:
        self.update.start()

    def stop(self) -> None:
        self.update.cancel()

    def choose(self) -> tuple[discord.Status, discord.BaseActivity]:
        title = _now_playing(self.bot)

        if title:
            return discord.Status.online, discord.Activity(type=discord.ActivityType.listening, name=title[:120])

        if datetime.now(PARIS).hour in NIGHT_HOURS:
            return discord.Status.idle, discord.CustomActivity(name="Dort 💤")

        return discord.Status.online, discord.CustomActivity(name=self._idle_text())

    @tasks.loop(seconds=30)
    async def update(self) -> None:
        self.ticks += 1
        status, activity = self.choose()
        key = (status, activity.type, activity.name)

        # Discord limite les changements de statut : on n'envoie que s'il a changé.
        if key != self.current:
            self.current = key
            await self.bot.change_presence(status=status, activity=activity)

    @update.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()
