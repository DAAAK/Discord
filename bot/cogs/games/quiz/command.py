import asyncio

import discord
from discord import app_commands

from services.economy import gained_text, reward_game
from services.i18n import t
from utils.checks import channel_only
from utils.collector import MessageCollector

from cogs.gacha.anilist import Character
from cogs.gacha.roll import give_xp

from cogs.games.replay import ReplayView

from .fuzzy import is_right
from .picture import STAGE_SECONDS, STAGES, name_answers, pick_character, pixelated, sharpen_picture

# Difficulté : parmi combien des persos les plus aimés d'AniList, et l'XP gagnée
DIFFICULTIES = {"facile": (200, 20), "normal": (1000, 40), "difficile": (5000, 80)}


class QuizCommand:

    @app_commands.command(name="quiz-perso", description="Devine le perso d'anime caché derrière une image pixelisée.")
    @app_commands.describe(difficulte="Facile : persos très connus. Difficile : n'importe lequel des 5 000.")
    @app_commands.choices(difficulte=[
        app_commands.Choice(name="Facile", value="facile"),
        app_commands.Choice(name="Normal", value="normal"),
        app_commands.Choice(name="Difficile", value="difficile"),
    ])
    @channel_only("games")
    async def quiz_perso(self, interaction: discord.Interaction,
                         difficulte: app_commands.Choice[str] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        channel = interaction.channel
        top, xp = DIFFICULTIES[difficulte.value if difficulte else "normal"]

        if channel.id in self.quiz_channels:
            await interaction.response.send_message(t(language, "quiz.running"), ephemeral=True)
            return

        self.quiz_channels.add(channel.id)
        try:
            await interaction.response.defer()
            picked = await pick_character(top)

            if picked is None:
                await interaction.followup.send(t(language, "quiz.unavailable"))
                return

            character, picture = picked
            message = await interaction.followup.send(
                t(language, "quiz.question", seconds=STAGE_SECONDS), file=pixelated(picture, STAGES[0]), wait=True,
            )
            winner = await self._quiz_answer(channel, name_answers(character.name), message, picture, language)
            replay = await ReplayView.create(self, self.quiz_perso, interaction.guild_id, difficulte=difficulte)
            await self._quiz_reveal(channel, character, winner, xp, language, replay)
        finally:
            self.quiz_channels.discard(channel.id)

    async def _quiz_answer(self, channel, answers: set[str], message, picture, language: str):
        """Le premier bon message, ou None. Tous les messages sont gardés pendant que l'image
        devient plus nette (avant, ceux envoyés pendant le changement d'image étaient perdus)."""
        deadline = asyncio.get_running_loop().time() + STAGE_SECONDS * len(STAGES)
        sharpen = asyncio.create_task(sharpen_picture(message, picture, language))

        try:
            async with MessageCollector(self.bot, channel.id) as messages:
                while (candidate := await messages.next(deadline)) is not None:
                    if is_right(candidate.content, answers):
                        return candidate
            return None
        finally:
            sharpen.cancel()

    async def _quiz_reveal(self, channel, character: Character, winner, xp: int, language: str, replay) -> None:
        anime = character.anime or t(language, "gacha.unknown_anime")
        embed = discord.Embed(title=character.name, url=character.url, description=f"*{anime}*", color=0x3498DB)

        if character.image:
            embed.set_image(url=character.image)
        if winner is None:
            replay.message = await channel.send(t(language, "quiz.timeout", name=character.name), embed=embed, view=replay)
            return

        await winner.add_reaction("✅")
        wins = await self.bot.database.add_quiz_win(winner.guild.id, winner.author.id)
        gained = await give_xp(self.bot, winner.author, xp, channel)
        embed.set_footer(text=t(language, "quiz.wins", count=wins))
        coins, economy = await reward_game(self.bot, winner.author, "quizWin")
        text = t(language, "quiz.found", user=winner.author.mention, name=character.name)
        text += (t(language, "quiz.xp", xp=gained) if gained else "") + (" " + gained_text(language, coins, economy)
                                                                          if coins else "")
        replay.message = await channel.send(text, embed=embed, view=replay)
