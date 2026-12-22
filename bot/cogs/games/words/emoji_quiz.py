"""/quiz-emoji : trois emojis, un anime à deviner (jamais la même suite pour un anime, animes variés). Le premier qui écrit le titre exact gagne ;
un indice (première lettre de chaque mot) arrive à la moitié du temps."""
import asyncio

import discord
from discord import app_commands

from cogs.blindtest.answers import normalize
from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

from .emoji_list import choose
from .rounds import hint, reward_winner, wait_answer

SECONDS = 40


async def pick_anime(database, guild_id: int) -> tuple[str, str, set[str]]:
    """Un anime pas sorti récemment sur ce serveur, avec une suite d'emojis différente des fois d'avant."""
    anime, emojis = choose(await database.emoji_quiz_history(guild_id))
    await database.record_emoji_quiz(guild_id, anime.title, emojis)
    return emojis, anime.title, {normalize(answer) for answer in (anime.title, *anime.answers)}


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
            emojis, title, answers = await pick_anime(self.bot.database, interaction.guild_id)
            await interaction.response.send_message(t(language, "words.emoji_question", emojis=emojis,
                                                      seconds=SECONDS))
            winner, _ = await wait_answer(self.bot, channel.id, answers, SECONDS, _send_hint(channel, title, language))
            replay = await ReplayView.create(self, self.quiz_emoji, interaction.guild_id)

            if winner is None:
                text = t(language, "words.timeout", answer=title)
            else:
                text = t(language, "words.found", user=winner.author.mention, answer=title)
                text += await reward_winner(self.bot, winner, language, "emojiWin", "emojiXp")
            replay.message = await channel.send(text, view=replay)
        finally:
            self.quiz_channels.discard(channel.id)
