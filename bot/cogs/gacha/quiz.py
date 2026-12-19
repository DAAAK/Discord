import asyncio

import discord
from discord import app_commands

from cogs.blindtest.answers import is_correct
from services.i18n import t
from utils.checks import channel_only

from .anilist import Character
from .quiz_image import name_answers, pick_character, pixelated

# Difficulté : parmi combien des persos les plus aimés d'AniList, et l'XP gagnée
DIFFICULTIES = {"facile": (200, 20), "normal": (1000, 40), "difficile": (5000, 80)}
STAGES = (6, 12, 24)  # carrés de large : de très flou à reconnaissable
STAGE_SECONDS = 12


class GachaQuizCommand:

    @app_commands.command(name="quiz-perso", description="Devine le perso d'anime caché derrière une image pixelisée.")
    @app_commands.describe(difficulte="Facile : persos très connus. Difficile : n'importe lequel des 5 000.")
    @app_commands.choices(difficulte=[
        app_commands.Choice(name="Facile", value="facile"),
        app_commands.Choice(name="Normal", value="normal"),
        app_commands.Choice(name="Difficile", value="difficile"),
    ])
    @channel_only("gacha")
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
            await self._quiz_reveal(channel, character, winner, xp, language)
        finally:
            self.quiz_channels.discard(channel.id)

    async def _quiz_answer(self, channel, answers: set[str], message, picture, language: str):
        """Le premier bon message, ou None ; l'image devient plus nette à chaque étape."""
        def check(candidate: discord.Message) -> bool:
            return (candidate.channel.id == channel.id and not candidate.author.bot
                    and is_correct(candidate.content, answers))

        for stage, blocks in enumerate(STAGES):
            if stage:
                text = t(language, "quiz.clearer", stage=stage + 1, stages=len(STAGES))
                await message.edit(content=text, attachments=[pixelated(picture, blocks)])
            try:
                return await self.bot.wait_for("message", check=check, timeout=STAGE_SECONDS)
            except asyncio.TimeoutError:
                continue

        return None

    async def _quiz_reveal(self, channel, character: Character, winner, xp: int, language: str) -> None:
        anime = character.anime or t(language, "gacha.unknown_anime")
        embed = discord.Embed(title=character.name, url=character.url, description=f"*{anime}*", color=0x3498DB)

        if character.image:
            embed.set_image(url=character.image)
        if winner is None:
            await channel.send(t(language, "quiz.timeout", name=character.name), embed=embed)
            return

        await winner.add_reaction("✅")
        wins = await self.bot.database.add_quiz_win(winner.guild.id, winner.author.id)
        gained = await self._reward(winner.author, xp, channel)
        embed.set_footer(text=t(language, "quiz.wins", count=wins))
        text = t(language, "quiz.found", user=winner.author.mention, name=character.name)
        await channel.send(text + (t(language, "quiz.xp", xp=gained) if gained else ""), embed=embed)
