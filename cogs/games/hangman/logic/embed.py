import discord


class HangmanEmbedMixin:

    # =====================================================
    # EMBED
    # =====================================================

    def create_embed(
        self,
        message: str | None = None,
    ) -> discord.Embed:

        if self.finished and self.is_won():

            color = discord.Color.green()
            title = "🏆 Hangman — Victoire !"

        elif self.finished:

            color = discord.Color.red()
            title = "💀 Hangman — Perdu !"

        else:

            color = discord.Color.blurple()
            title = "🎮 Hangman"

        embed = discord.Embed(
            title=title,
            color=color,
        )

        if self.finished and not self.is_won():

            word_display = (
                f"~~{self.display_word()}~~\n\n" f"💀 Le mot était : **{self.word}**"
            )

        else:

            word_display = f"```text\n" f"{self.display_word()}\n" f"```"

        embed.add_field(
            name="Mot",
            value=word_display,
            inline=False,
        )

        wrong = " ".join(sorted(self.wrong_letters)) if self.wrong_letters else "Aucune"

        embed.add_field(
            name="❌ Lettres incorrectes",
            value=wrong,
            inline=True,
        )

        embed.add_field(
            name="❤️ Essais",
            value=(f"**{self.MAX_ERRORS - self.errors}**" f"/{self.MAX_ERRORS}"),
            inline=True,
        )

        if message:
            embed.add_field(
                name="📢",
                value=message,
                inline=False,
            )

        embed.set_footer(text=(f"Partie lancée par " f"{self.started_by.display_name}"))

        return embed
