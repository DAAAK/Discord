import asyncio

import discord
from discord.ext import commands

import config
from cogs.music.constants import FFMPEG_OPTIONS
from cogs.music.ytdl import extract_stream_url
from services.i18n import t

from .answers import expected_answers, is_correct
from .tracks import Song, clip_start

CLIP_SECONDS = 15  # durée de l'extrait joué
ANSWER_SECONDS = 25  # on peut encore répondre 10 s après la fin de l'extrait
PAUSE_SECONDS = 4
XP_PER_WIN = 25
MEDALS = ["🥇", "🥈", "🥉"]


class BlindtestGame:
    """Une partie : un extrait par manche, le premier qui écrit le titre gagne de l'XP."""

    def __init__(self, bot: commands.Bot, channel, voice: discord.VoiceClient, songs: list[Song], language: str):
        self.bot, self.channel, self.voice = bot, channel, voice
        self.songs, self.language = songs, language
        self.scores: dict[int, int] = {}

    def _t(self, key: str, **values) -> str:
        return t(self.language, key, **values)

    async def run(self) -> None:
        try:
            for number, song in enumerate(self.songs, start=1):
                await self._round(number, song)
                await asyncio.sleep(PAUSE_SECONDS)
        finally:  # fin normale ou /blindtest-stop : scores et départ du vocal
            if self.voice.is_connected():
                await self.voice.disconnect(force=True)
            await self.channel.send(embed=self.scoreboard())

    async def _play(self, song: Song) -> bool:
        try:
            stream = await asyncio.to_thread(extract_stream_url, song.url, song.title)
        except Exception as error:
            print(f"⚠️ Blind test : extrait illisible ({song.title}) : {error}")
            return False

        before = f"-ss {clip_start(song.duration)} {FFMPEG_OPTIONS['before_options']}"
        options = f"-vn -t {CLIP_SECONDS}"
        source = discord.FFmpegOpusAudio(stream, executable=config.FFMPEG_PATH, before_options=before, options=options)
        self.voice.play(source)
        return True

    async def _round(self, number: int, song: Song) -> None:
        if not await self._play(song):
            await self.channel.send(self._t("blindtest.skipped"))
            return

        await self.channel.send(self._t("blindtest.round", number=number, total=len(self.songs), seconds=CLIP_SECONDS))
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
            return

        self.scores[winner.author.id] = self.scores.get(winner.author.id, 0) + 1
        await winner.add_reaction("✅")
        await self.channel.send(self._t("blindtest.found", user=winner.author.mention, title=song.title, xp=XP_PER_WIN))
        await self._reward(winner.author)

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
