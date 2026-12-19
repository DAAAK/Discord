import discord

from cogs.games.hangman.logic.game import HangmanGame


class HangmanWordProcessing:

    async def process_hangman_word(
        self,
        message: discord.Message,
        game: HangmanGame,
        guess: str,
    ) -> None:

        # =====================================================
        # BON MOT
        # =====================================================

        if guess == game.word:

            for char in game.word:

                if char.isalpha():
                    game.guessed_letters.add(char)

            game.finished = True

            embed = game.create_embed(
                f"🏆 {message.author.mention} "
                f"a trouvé le mot complet : "
                f"**{game.word}** !"
            )

            await game.message.edit(embed=embed)

            self.active_hangman_games.pop(
                message.channel.id,
                None,
            )

            return

        # =====================================================
        # MAUVAIS MOT
        # =====================================================

        game.errors += 1

        if game.errors >= game.MAX_ERRORS:

            game.finished = True

            embed = game.create_embed(
                f"💀 {message.author.mention} "
                f"a proposé **{guess}**.\n"
                f"Ce n'était pas le bon mot.\n\n"
                f"Le mot était **{game.word}**."
            )

            await game.message.edit(embed=embed)

            self.active_hangman_games.pop(
                message.channel.id,
                None,
            )

            return

        embed = game.create_embed(
            f"❌ {message.author.mention} "
            f"a proposé **{guess}**.\n"
            f"Ce n'est pas le bon mot."
        )

        await game.message.edit(embed=embed)
