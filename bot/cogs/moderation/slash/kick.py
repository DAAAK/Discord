import discord
from discord import app_commands

from services.modlog import send_log
from utils.checks import requires_permissions


class KickCommandMixin:

    # =====================================================
    # /KICK
    # =====================================================

    @app_commands.command(name="kick", description="Expulse un utilisateur du serveur.")
    @app_commands.describe(
        user="Utilisateur à expulser", reason="Raison de l'expulsion"
    )
    @requires_permissions(kick_members=True)
    async def kick(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        reason: str | None = None,
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        if interaction.guild is None:
            await interaction.followup.send(
                "❌ Cette commande doit être utilisée dans un serveur.", ephemeral=True
            )
            return

        if user.id == interaction.user.id:
            await interaction.followup.send(
                "❌ Tu ne peux pas t'expulser toi-même.", ephemeral=True
            )
            return

        if self.bot.user and user.id == self.bot.user.id:
            await interaction.followup.send(
                "❌ Tu ne peux pas expulser le bot.", ephemeral=True
            )
            return

        try:

            await user.kick(reason=reason or (f"Kick par {interaction.user}"))

        except discord.Forbidden:

            await interaction.followup.send(
                "❌ Je n'ai pas la permission d'expulser "
                "cet utilisateur. Vérifie la hiérarchie des rôles.",
                ephemeral=True,
            )
            return

        except discord.HTTPException as error:

            print(f"❌ Erreur /kick : {error}")

            await interaction.followup.send(
                "❌ Impossible d'expulser cet utilisateur.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title="👢 Utilisateur expulsé", color=discord.Color.orange()
        )

        embed.add_field(name="Utilisateur", value=f"{user} ({user.id})", inline=False)

        embed.add_field(name="Modérateur", value=interaction.user.mention, inline=False)

        embed.add_field(name="Raison", value=reason or "Aucune raison", inline=False)

        await interaction.followup.send(embed=embed, ephemeral=True)
        await send_log(self.bot, interaction.guild, embed)
