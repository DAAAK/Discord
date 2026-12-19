"""/quiz-emoji : trois emojis, un anime à deviner. Le premier qui écrit le titre exact gagne ;
un indice (première lettre de chaque mot) arrive à la moitié du temps."""
import asyncio
import random
from collections import deque

import discord
from discord import app_commands

from cogs.blindtest.answers import normalize
from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

from .emoji_list import ANIMES
from .rounds import hint, reward_winner, wait_answer

SECONDS = 40
XP = 20
RECENT = deque(maxlen=25)  # titres déjà sortis récemment : pas deux fois le même de suite


def pick_anime() -> tuple[str, str, set[str]]:
    emojis, title, others = random.choice([anime for anime in ANIMES if anime[1] not in RECENT])
    RECENT.append(title)
    return emojis, title, {normalize(answer) for answer in (title, *others)}


async def _send_hint(channel, title: str, language: str) -> None:
    await asyncio.sleep(SECONDS / 2)
    await channel.send(t(language, "words.hint", hint=hint(normalize(title).upper())))


class EmojiQuizCommand:

    @app_commands.command(name="quiz-emoji", description="Devine l'anime caché derrière trois emojis.")
    @channel_only("games")
    async def quiz_emoji(self, interaction: discord.Interaction) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        channel = interaction.channel

        if channel.id in self.quiz_channels:
            await interaction.response.send_message(t(language, "quiz.running"), ephemeral=True)
            return

        self.quiz_channels.add(channel.id)
        try:
            emojis, title, answers = pick_anime()
            await interaction.response.send_message(t(language, "words.emoji_question", emojis=emojis,
                                                      seconds=SECONDS))
            winner, _ = await wait_answer(self.bot, channel.id, answers, SECONDS, _send_hint(channel, title, language))
            replay = await ReplayView.create(self, self.quiz_emoji, interaction.guild_id)

            if winner is None:
                text = t(language, "words.timeout", answer=title)
            else:
                text = t(language, "words.found", user=winner.author.mention, answer=title)
                text += await reward_winner(self.bot, winner, XP, language, "emojiWin")
            replay.message = await channel.send(text, view=replay)
        finally:
            self.quiz_channels.discard(channel.id)
