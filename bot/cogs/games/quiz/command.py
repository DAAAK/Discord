import discord
from discord import app_commands

from services.gods import with_bonus
from services.i18n import t
from services.rubilax import failure_quip
from utils.checks import channel_only

from cogs.gacha.anilist import Character

from cogs.games.replay import ReplayView
from cogs.games.words.rounds import reward_winner, wait_answer

from .krosmoz import pick_krosmoz, reveal_files
from .obscure import STAGE_SECONDS, STAGES, hidden, sharpen_picture, stage_at
from .picture import name_answers, pick_character
from .rules import DIFFICULTIES, speed_points


class QuizCommand:

    @app_commands.command(name="quiz-perso", description="Devine le perso (anime, ou Dofus / Wakfu) caché derrière une image.")
    @app_commands.describe(difficulte="Facile : persos très connus. Difficile : n'importe lequel des 5 000.",
                           image="Pixelisée (gros carrés) ou floue. Plus tu trouves tôt, plus tu gagnes.",
                           univers="Persos d'anime (AniList) ou du Krosmoz : séries Wakfu et Dofus, et les dieux.")
    @app_commands.choices(difficulte=[
        app_commands.Choice(name="Facile", value="facile"),
        app_commands.Choice(name="Normal", value="normal"),
        app_commands.Choice(name="Difficile", value="difficile"),
    ], image=[
        app_commands.Choice(name="Pixelisée", value="pixel"),
        app_commands.Choice(name="Floue", value="flou"),
    ], univers=[
        app_commands.Choice(name="Anime", value="anime"),
        app_commands.Choice(name="Krosmoz (Dofus / Wakfu)", value="krosmoz"),
    ])
    @channel_only("games")
    async def quiz_perso(self, interaction: discord.Interaction, difficulte: app_commands.Choice[str] | None = None,
                         image: app_commands.Choice[str] | None = None,
                         univers: app_commands.Choice[str] | None = None) -> None:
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
            krosmoz = univers is not None and univers.value == "krosmoz"
            picked = await (pick_krosmoz(interaction.guild_id) if krosmoz else pick_character(top))
            if picked is None:
                await interaction.followup.send(t(language, "quiz.unavailable_krosmoz" if krosmoz else "quiz.unavailable"))
                return
            character, picture, answers = picked if krosmoz else (*picked, name_answers(picked[0].name))
            total = await with_bonus(self.bot, interaction.guild_id, interaction.user.id, "time",  # Xélor (/dieu)
                                     STAGE_SECONDS * len(STAGES))
            message = await interaction.followup.send(
                t(language, "quiz.question_krosmoz" if krosmoz else "quiz.question", seconds=STAGE_SECONDS), file=hidden(picture, 0, style), wait=True,
            )
            winner, seconds = await wait_answer(self.bot, channel.id, answers, total,
                                                sharpen_picture(message, picture, language, style))
            replay = await ReplayView.create(self, self.quiz_perso, interaction.guild_id, difficulte=difficulte,
                                             image=image, univers=univers)
            await self._quiz_reveal(channel, character, winner, stage_at(seconds), xp_key, language, replay, picture)
        finally:
            self.quiz_channels.discard(channel.id)

    async def _quiz_reveal(self, channel, character: Character, winner, stage: int, xp_key: str, language: str,
                           replay, picture=None) -> None:
        anime = character.anime or t(language, "gacha.unknown_anime")
        embed = discord.Embed(title=character.name, url=character.url, description=f"*{anime}*", color=0x3498DB)

        if character.image:
            embed.set_image(url=character.image)
        files = reveal_files(character, picture)  # Krosmoz : l'image nette, jointe au message
        if winner is None:
            text = t(language, "quiz.timeout", name=character.name) + await failure_quip(self.bot, channel.guild.id, language)
            replay.message = await channel.send(text, embed=embed, view=replay, files=files)
            return

        wins = await self.bot.database.add_quiz_win(winner.guild.id, winner.author.id)
        options = await self.bot.guild_settings.options(channel.guild.id, "economy")
        points = speed_points(stage, options["quizSpeedBonus"])
        embed.set_footer(text=t(language, "quiz.wins", count=wins))
        text = t(language, "quiz.found", user=winner.author.mention, name=character.name)
        text += await reward_winner(self.bot, winner, language, "quizWin", xp_key, points, character.anime)
        text += "\n" + t(language, "quiz.speed", stage=stage + 1, stages=len(STAGES), points=points)
        replay.message = await channel.send(text, embed=embed, view=replay, files=files)
