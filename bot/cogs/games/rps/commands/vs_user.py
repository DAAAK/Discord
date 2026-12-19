import discord
from discord import app_commands

from cogs.games.rps.views.challenge import RPSChallengeView


class RPSVsUser:

    async def rps_vs_user(
        self,
        interaction: discord.Interaction,
        choice: app_commands.Choice[str],
        user: discord.Member,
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

        # Le choix du challenger est enregistré,
        # mais surtout PAS affiché avant que l'autre joue.

        view = RPSChallengeView(
            cog=self,
            challenger=interaction.user,
            opponent=user,
            challenger_choice=choice.value,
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

        embed.set_footer(text="Le défi expire dans 60 secondes.")

        await interaction.response.send_message(
            embed=embed,
            view=view,
        )

        view.message = await interaction.original_response()
