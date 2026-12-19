import asyncio

import discord
from discord.ext import commands

from services.i18n import t

from .round import RoundMixin
from .song import Song

PAUSE_SECONDS = 4
XP_PER_WIN = 25  # par point (titre, anime ou film trouvé)
MEDALS = ["🥇", "🥈", "🥉"]


class BlindtestGame(RoundMixin):
    """Une partie : un extrait par manche ; chaque bonne réponse rapporte 1 point et de l'XP."""

    xp_per_point = XP_PER_WIN

    def __init__(self, bot: commands.Bot, channel, voice: discord.VoiceClient, songs: list[Song], rounds: int,
                 language: str, replay: discord.ui.View | None = None):
        self.bot, self.channel, self.voice, self.replay = bot, channel, voice, replay
        # Les morceaux en trop servent de remplaçants quand un extrait est illisible
        self.pool, self.rounds, self.language = iter(songs), min(rounds, len(songs)), language
        self.scores: dict[int, int] = {}

    def _t(self, key: str, **values) -> str:
        return t(self.language, key, **values)

    async def run(self) -> None:
        try:
            for number in range(1, self.rounds + 1):
                if not await self._round(number):
                    await self.channel.send(self._t("blindtest.unplayable"))
                    break
                await asyncio.sleep(PAUSE_SECONDS)
        finally:  # fin normale ou /blindtest-stop : scores et départ du vocal
            if self.voice.is_connected():
                await self.voice.disconnect(force=True)
            message = await self.channel.send(embed=self.scoreboard(), view=self.replay)
            if self.replay is not None:
                self.replay.message = message

    async def _reward(self, member: discord.Member) -> None:
        leveled_up, level, xp = await self.bot.database.add_xp(member.guild.id, member.id, member.display_name, XP_PER_WIN)

        if leveled_up:
            await self.bot.xp_service.send_level_up(member, level, xp, self.channel)

    def scoreboard(self) -> discord.Embed:
        ranking = sorted(self.scores.items(), key=lambda item: item[1], reverse=True)
        lines = [
            self._t("blindtest.score_line", medal=MEDALS[i] if i < 3 else f"`#{i + 1}`", user=f"<@{user_id}>", points=points)
            for i, (user_id, points) in enumerate(ranking)
        ]
        embed = discord.Embed(title=self._t("blindtest.end_title"), color=discord.Color.gold())
        embed.description = "\n".join(lines) or self._t("blindtest.no_winner")
        return embed
