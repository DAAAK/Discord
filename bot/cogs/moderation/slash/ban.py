import discord
from discord import app_commands

from services.modlog import remember_bot_ban, send_log
from utils.checks import requires_permissions


class BanCommandMixin:

    # =====================================================
    # /BAN
    # =====================================================

    @app_commands.command(name="ban", description="Bannit un utilisateur du serveur.")
    @app_commands.describe(user="Utilisateur à bannir", reason="Raison du bannissement")
    @requires_permissions(ban_members=True)
    async def ban(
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
                "❌ Tu ne peux pas te bannir toi-même.", ephemeral=True
            )
            return

        if user.id == self.bot.user.id:
            await interaction.followup.send(
                "❌ Tu ne peux pas bannir le bot.", ephemeral=True
            )
            return

        try:
            remember_bot_ban(interaction.guild.id, user.id)
            await user.ban(reason=reason or (f"Ban par {interaction.user}"))

        except discord.Forbidden:
            await interaction.followup.send(
                "❌ Je n'ai pas la permission de bannir "
                "cet utilisateur. Vérifie la hiérarchie des rôles.",
                ephemeral=True,
            )
            return

        except discord.HTTPException as error:
            print(f"❌ Erreur /ban : {error}")

            await interaction.followup.send(
                "❌ Impossible de bannir cet utilisateur.", ephemeral=True
            )
            return

        embed = discord.Embed(title="🔨 Utilisateur banni", color=discord.Color.red())

        embed.add_field(name="Utilisateur", value=f"{user} ({user.id})", inline=False)

        embed.add_field(name="Modérateur", value=interaction.user.mention, inline=False)

        embed.add_field(name="Raison", value=reason or "Aucune raison", inline=False)

        await interaction.followup.send(embed=embed, ephemeral=True)
        await send_log(self.bot, interaction.guild, embed)
