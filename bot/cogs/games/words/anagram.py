"""/anagramme : le nom d'un perso d'anime connu, lettres mélangées. Le premier qui écrit le nom exact
(le nom complet : prénom et nom, dans un sens ou dans l'autre) gagne ; à la moitié du temps, l'anime est donné en indice."""
import asyncio
import random

import discord
from discord import app_commands

from cogs.blindtest.answers import normalize
from services.gods import with_bonus
from services.i18n import t
from services.rubilax import failure_quip
from utils.checks import channel_only

from cogs.gacha.anilist import AniListUnavailable, Character, character_at
from cogs.games.quiz.picture import full_name_answers
from cogs.games.replay import ReplayView

from .rounds import reward_winner, wait_answer

SECONDS = 45
TOP = 300  # parmi les 300 persos les plus aimés d'AniList : des noms qu'on peut connaître
PICK_TRIES = 3


def scramble(name: str) -> str:
    """« Monkey D. Luffy » → « YKMNOE  D  FFLUY » : chaque mot mélangé (et différent de l'original si possible)."""
    words = []
    for word in normalize(name).upper().split():
        letters = list(word)
        for _ in range(10):
            random.shuffle(letters)
            if "".join(letters) != word:
                break
        words.append("".join(letters))
    return "  ".join(words)


async def pick_name() -> Character | None:
    for _ in range(PICK_TRIES):
        try:
            character = await character_at(random.randint(1, TOP))
        except AniListUnavailable:
            continue
        if full_name_answers(character.name):
            return character
    return None


async def _send_hint(channel, character: Character, language: str, seconds: float) -> None:
    await asyncio.sleep(seconds / 2)
    if character.anime:
        await channel.send(t(language, "words.anagram_hint", anime=character.anime))


class AnagramCommand:

    @app_commands.command(name="anagramme", description="Remets dans l'ordre les lettres du nom d'un perso d'anime.")
    @channel_only("games")
    async def anagramme(self, interaction: discord.Interaction) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        channel = interaction.channel

        if channel.id in self.quiz_channels:
            await interaction.response.send_message(t(language, "quiz.running"), ephemeral=True)
            return

        self.quiz_channels.add(channel.id)
        try:
            await interaction.response.defer()
            character = await pick_name()
            if character is None:
                await interaction.followup.send(t(language, "quiz.unavailable"))
                return

            seconds = await with_bonus(self.bot, interaction.guild_id, interaction.user.id, "time", SECONDS)  # Xélor
            await interaction.followup.send(t(language, "words.anagram_question", letters=scramble(character.name),
                                              seconds=seconds))
            winner, _ = await wait_answer(self.bot, channel.id, full_name_answers(character.name), seconds,
                                          _send_hint(channel, character, language, seconds))
            replay = await ReplayView.create(self, self.anagramme, interaction.guild_id)
            await _reveal(self.bot, channel, character, winner, language, replay)
        finally:
            self.quiz_channels.discard(channel.id)


async def _reveal(bot, channel, character: Character, winner, language: str, replay) -> None:
    embed = discord.Embed(title=character.name, url=character.url, color=0x1ABC9C,
                          description=f"*{character.anime or t(language, 'gacha.unknown_anime')}*")
    if character.image:
        embed.set_thumbnail(url=character.image)

    if winner is None:
        text = t(language, "words.timeout", answer=character.name) + await failure_quip(bot, channel.guild.id, language)
    else:
        text = t(language, "words.found", user=winner.author.mention, answer=character.name)
        text += await reward_winner(bot, winner, language, "anagramWin", "anagramXp", anime=character.anime)
    replay.message = await channel.send(text, embed=embed, view=replay)
