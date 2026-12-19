import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from cogs.gacha.anilist import Character

from cogs.games.replay import ReplayView
from cogs.games.words.rounds import reward_winner, wait_answer

from .obscure import STAGE_SECONDS, STAGES, hidden, sharpen_picture, stage_at
from .picture import name_answers, pick_character

# Difficulté : parmi combien des persos les plus aimés d'AniList, et le réglage d'XP (onglet XP du site)
DIFFICULTIES = {"facile": (200, "quizXpEasy"), "normal": (1000, "quizXpNormal"), "difficile": (5000, "quizXpHard")}


def speed_points(stage: int, bonus: int = 3) -> int:
    """Plus l'image était cachée, plus ça rapporte : ×`bonus` à la 1re image, un de moins à chaque image,
    jamais moins de ×1 (`bonus` : quizSpeedBonus de l'économie ; 1 = pas de bonus)."""
    return max(1, bonus - stage)


class QuizCommand:

    @app_commands.command(name="quiz-perso", description="Devine le perso d'anime caché derrière une image pixelisée.")
    @app_commands.describe(difficulte="Facile : persos très connus. Difficile : n'importe lequel des 5 000.",
                           image="Pixelisée (gros carrés) ou floue. Plus tu trouves tôt, plus tu gagnes.")
    @app_commands.choices(difficulte=[
        app_commands.Choice(name="Facile", value="facile"),
        app_commands.Choice(name="Normal", value="normal"),
        app_commands.Choice(name="Difficile", value="difficile"),
    ], image=[
        app_commands.Choice(name="Pixelisée", value="pixel"),
        app_commands.Choice(name="Floue", value="flou"),
    ])
    @channel_only("games")
    async def quiz_perso(self, interaction: discord.Interaction, difficulte: app_commands.Choice[str] | None = None,
                         image: app_commands.Choice[str] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        channel = interaction.channel
        top, xp_key = DIFFICULTIES[difficulte.value if difficulte else "normal"]
        style = image.value if image else "pixel"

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
                t(language, "quiz.question", seconds=STAGE_SECONDS), file=hidden(picture, 0, style), wait=True,
            )
            winner, seconds = await wait_answer(self.bot, channel.id, name_answers(character.name),
                                                STAGE_SECONDS * len(STAGES),
                                                sharpen_picture(message, picture, language, style))
            replay = await ReplayView.create(self, self.quiz_perso, interaction.guild_id, difficulte=difficulte,
                                             image=image)
            await self._quiz_reveal(channel, character, winner, stage_at(seconds), xp_key, language, replay)
        finally:
            self.quiz_channels.discard(channel.id)

    async def _quiz_reveal(self, channel, character: Character, winner, stage: int, xp_key: str, language: str,
                           replay) -> None:
        anime = character.anime or t(language, "gacha.unknown_anime")
        embed = discord.Embed(title=character.name, url=character.url, description=f"*{anime}*", color=0x3498DB)

        if character.image:
            embed.set_image(url=character.image)
        if winner is None:
            replay.message = await channel.send(t(language, "quiz.timeout", name=character.name), embed=embed, view=replay)
            return

        wins = await self.bot.database.add_quiz_win(winner.guild.id, winner.author.id)
        options = await self.bot.guild_settings.options(channel.guild.id, "economy")
        points = speed_points(stage, options["quizSpeedBonus"])
        embed.set_footer(text=t(language, "quiz.wins", count=wins))
        text = t(language, "quiz.found", user=winner.author.mention, name=character.name)
        text += await reward_winner(self.bot, winner, language, "quizWin", xp_key, points)
        text += "\n" + t(language, "quiz.speed", stage=stage + 1, stages=len(STAGES), points=points)
        replay.message = await channel.send(text, embed=embed, view=replay)
