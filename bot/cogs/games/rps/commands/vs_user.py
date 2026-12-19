import discord
from discord import app_commands

from services.economy import coins, place_bet
from services.i18n import t

from cogs.games.rps.views.challenge import RPSChallengeView


class RPSVsUser:

    async def rps_vs_user(
        self,
        interaction: discord.Interaction,
        choice: app_commands.Choice[str],
        user: discord.Member,
        bet: int | None = None,
    ) -> None:

        if user.id == interaction.user.id:

            await interaction.response.send_message(
                "❌ Tu ne peux pas te défier toi-même.",
                ephemeral=True,
            )

            return

        if user.bot:

            await interaction.response.send_message(
                "❌ Tu ne peux pas défier un autre bot. "
                "Laisse `user` vide pour jouer contre K.R.O.T.E.",
                ephemeral=True,
            )

            return

        if not isinstance(interaction.user, discord.Member):

            await interaction.response.send_message(
                "❌ Impossible de créer le duel.",
                ephemeral=True,
            )

            return

        # Mise : celle du challenger est retirée tout de suite (rendue si le défi expire)
        options = bet and await place_bet(self.bot, interaction, bet)
        if bet and options is None:
            return

        # Le choix du challenger est enregistré,
        # mais surtout PAS affiché avant que l'autre joue.

        view = RPSChallengeView(
            cog=self,
            challenger=interaction.user,
            opponent=user,
            challenger_choice=choice.value,
            bet=bet,
            options=options or None,
        )

        embed = discord.Embed(
            title="⚔️ Défi Pierre • Papier • Ciseaux",
            description=(
                f"{interaction.user.mention} défie "
                f"{user.mention} !\n\n"
                f"🔒 **{interaction.user.display_name} a déjà joué.**\n"
                f"⏳ {user.mention}, à toi de choisir !"
            ),
            color=discord.Color.blurple(),
        )

        embed.add_field(
            name="Adversaires",
            value=(f"{interaction.user.mention}\n" f"**VS**\n" f"{user.mention}"),
            inline=False,
        )

        if bet:
            language = await self.bot.guild_settings.language(interaction.guild_id)
            embed.add_field(name=t(language, "economy.duel_bet_title"),
                            value=t(language, "economy.duel_bet", amount=coins(bet, options)), inline=False)

        embed.set_footer(text="Le défi expire dans 60 secondes.")

        await interaction.response.send_message(
            embed=embed,
            view=view,
        )

        view.message = await interaction.original_response()
