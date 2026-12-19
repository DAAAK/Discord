import discord
from discord import app_commands

from services.permissions import minimal_invite_permissions

from ..embeds import module_warnings, permissions_embed
from ..views import is_admin


class PermissionsCommandMixin:

    # =====================================================
    # /PERMISSIONS
    # =====================================================

    @app_commands.command(
        name="permissions",
        description="Vérifie les permissions du bot pour les modules activés.",
    )
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.guild_only()
    async def permissions(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild

        if guild is None or not is_admin(interaction):
            await interaction.response.send_message(
                "❌ Il faut la permission **Gérer le serveur**.", ephemeral=True
            )
            return

        settings = await self.bot.guild_settings.get(guild.id) or {}
        modules = settings.get("modules", [])
        channels = settings.get("channels", {})

        embed = permissions_embed(guild, modules)
        warnings = module_warnings(guild, modules, channels)

        if warnings:
            embed.add_field(name="⚠️ Par module", value="\n".join(warnings)[:1024], inline=False)

        # Ré-autoriser le bot avec ce lien ajoute uniquement les permissions utiles.
        url = discord.utils.oauth_url(
            self.bot.user.id,
            permissions=minimal_invite_permissions(modules),
            guild=guild,
            scopes=("bot", "applications.commands"),
        )

        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="Accorder les permissions", emoji="🔑", url=url))

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
