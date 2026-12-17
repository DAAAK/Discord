import random

import discord
from discord import app_commands

import config

from utils.checks import channel_only

from cogs.games.hangman.logic.game import HangmanGame


class HangmanCommands:

    # =====================================================
    # HANGMAN
    # =====================================================

    @app_commands.command(name="hangman", description="Lance une partie de pendu.")
    @channel_only(config.GAMES_CHANNEL_ID)
    async def hangman(
        self,
        interaction: discord.Interaction,
    ) -> None:

        if not isinstance(
            interaction.user,
            discord.Member,
        ):
            await interaction.response.send_message(
                "❌ Impossible de lancer la partie.",
                ephemeral=True,
            )
            return

        channel_id = interaction.channel_id

        # Une seule partie par salon
        if channel_id in self.active_hangman_games:

            game = self.active_hangman_games[channel_id]

            if not game.finished:

                await interaction.response.send_message(
                    "❌ Une partie de Hangman " "est déjà en cours.",
                    ephemeral=True,
                )
            return

        word = random.choice(self.HANGMAN_WORDS)

        game = HangmanGame(
            word=word,
            started_by=interaction.user,
        )

        self.active_hangman_games[channel_id] = game

        embed = game.create_embed(
            "💬 Envoyez une **lettre** ou " "le **mot complet** dans le chat !"
        )

        await interaction.response.send_message(embed=embed)

        game.message = await interaction.original_response()
