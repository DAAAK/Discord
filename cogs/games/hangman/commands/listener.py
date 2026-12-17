import discord
from discord.ext import commands

import config


class HangmanListener:

    @commands.Cog.listener()
    async def on_message(
        self,
        message: discord.Message,
    ) -> None:

        # Bots ignorés
        if message.author.bot:
            return

        # DMs ignorés
        if message.guild is None:
            return

        # Uniquement le salon Games
        if message.channel.id != config.GAMES_CHANNEL_ID:
            return

        game = self.active_hangman_games.get(message.channel.id)

        # Pas de partie active :
        # on ne touche à aucun message.
        if game is None:
            return

        if game.finished:
            return

        guess = message.content.strip().upper()

        if not guess:
            return

        # On ne considère que les lettres/mots
        if not guess.isalpha():
            return

        # =====================================================
        # SUPPRESSION DU MESSAGE
        # =====================================================

        try:
            await message.delete()

        except discord.Forbidden:
            print(
                "⚠️ Impossible de supprimer le message Hangman : "
                "permission Manage Messages manquante."
            )

        except discord.HTTPException as error:
            print(f"⚠️ Erreur suppression message Hangman : {error}")

        # =====================================================
        # UNE LETTRE
        # =====================================================

        if len(guess) == 1:

            await self.process_hangman_letter(
                message,
                game,
                guess,
            )

            return

        # =====================================================
        # MOT COMPLET
        # =====================================================

        await self.process_hangman_word(
            message,
            game,
            guess,
        )
