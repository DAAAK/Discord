import discord

from cogs.games.hangman.logic.game import HangmanGame


class HangmanLetterProcessing:

    async def process_hangman_letter(
        self,
        message: discord.Message,
        game: HangmanGame,
        letter: str,
    ) -> None:

        # Lettre déjà proposée
        if letter in game.guessed_letters or letter in game.wrong_letters:
            return

        # =====================================================
        # BONNE LETTRE
        # =====================================================

        if letter in game.word:

            game.guessed_letters.add(letter)

            # Partie gagnée
            if game.is_won():

                game.finished = True

                embed = game.create_embed(
                    f"🎉 {message.author.mention} "
                    f"a trouvé la dernière lettre !\n\n"
                    f"Le mot était **{game.word}**."
                )

                await self.finish_hangman(game, embed, message, winner=message.author)

                return

            embed = game.create_embed(
                f"✅ {message.author.mention} " f"a trouvé **{letter}** !"
            )

            await game.message.edit(embed=embed)

            return

        # =====================================================
        # MAUVAISE LETTRE
        # =====================================================

        game.wrong_letters.add(letter)

        game.errors += 1

        # Perdu
        if game.errors >= game.MAX_ERRORS:

            game.finished = True

            embed = game.create_embed(
                f"💀 Plus aucun essai !\n\n" f"Le mot était **{game.word}**."
            )

            await self.finish_hangman(game, embed, message)

            return

        embed = game.create_embed(
            f"❌ {message.author.mention} : " f"**{letter}** n'est pas dans le mot."
        )

        await game.message.edit(embed=embed)
