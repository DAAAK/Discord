import discord
from discord import app_commands

from services.economy import reward_game
from services.game_gain import game_gain_line
from services.xp.games import reward_game_xp, xp_text
from utils.checks import channel_only

from cogs.games.hangman.logic.game import HangmanGame
from cogs.games.hangman.logic.words import random_word
from cogs.games.replay import ReplayView


class HangmanCommands:

    # =====================================================
    # HANGMAN
    # =====================================================

    @app_commands.command(name="hangman", description="Lance une partie de pendu.")
    @channel_only("games")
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

        word = random_word(await self.bot.guild_settings.language(interaction.guild_id), interaction.guild_id)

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

    async def finish_hangman(self, game: HangmanGame, embed: discord.Embed, message: discord.Message,
                             winner: discord.Member | None = None) -> None:
        """Fin de partie (gagnée ou perdue) : dernier affichage, pièces du gagnant, bouton Rejouer."""
        if winner is not None:
            language = await self.bot.guild_settings.language(message.guild.id)
            gained, options = await reward_game(self.bot, winner, "hangmanWin")
            xp = await reward_game_xp(self.bot, winner, "hangmanXp", message.channel)
            won = await game_gain_line(self.bot, winner, language, gained, options, "hangmanWin")
            rewards = " ".join(part for part in (won, xp_text(language, xp)) if part)
            if rewards:
                embed.description = (embed.description or "") + "\n" + rewards
        view = await ReplayView.create(self, self.hangman, message.guild.id)
        await game.message.edit(embed=embed, view=view)
        view.message = game.message
        self.active_hangman_games.pop(message.channel.id, None)
