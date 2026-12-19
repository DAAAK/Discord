import asyncio

import discord
from discord.ext import commands

from services.i18n import t

from .answers import expected_answers, is_correct
from .clips import CLIP_SECONDS, clip_source, next_playable
from .tracks import Song

ANSWER_SECONDS = 25  # on peut encore répondre 10 s après la fin de l'extrait
PAUSE_SECONDS = 4
XP_PER_WIN = 25
MEDALS = ["🥇", "🥈", "🥉"]


class BlindtestGame:
    """Une partie : un extrait par manche, le premier qui écrit le titre gagne de l'XP."""

    def __init__(self, bot: commands.Bot, channel, voice: discord.VoiceClient, songs: list[Song], rounds: int,
                 language: str):
        self.bot, self.channel, self.voice = bot, channel, voice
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
            await self.channel.send(embed=self.scoreboard())

    async def _round(self, number: int) -> bool:
        """Une manche ; False si aucun morceau n'a pu être lu (la partie s'arrête)."""
        playable = await next_playable(self.pool)

        if playable is None:
            return False

        song, stream, headers = playable
        self.voice.play(clip_source(stream, headers, song))
        await self.channel.send(self._t("blindtest.round", number=number, total=self.rounds, seconds=CLIP_SECONDS))
        answers = expected_answers(song.title)

        def check(message: discord.Message) -> bool:
            return message.channel.id == self.channel.id and not message.author.bot and is_correct(message.content, answers)

        try:
            winner = await self.bot.wait_for("message", check=check, timeout=ANSWER_SECONDS)
        except asyncio.TimeoutError:
            winner = None
        finally:
            if self.voice.is_playing():
                self.voice.stop()

        if winner is None:
            await self.channel.send(self._t("blindtest.timeout", title=song.title))
            return True

        self.scores[winner.author.id] = self.scores.get(winner.author.id, 0) + 1
        await winner.add_reaction("✅")
        await self.channel.send(self._t("blindtest.found", user=winner.author.mention, title=song.title, xp=XP_PER_WIN))
        await self._reward(winner.author)
        return True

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
