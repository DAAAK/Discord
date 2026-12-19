import discord
from discord import app_commands

from utils.audit import audit
from utils.checks import requires_permissions

from ..views import RoleButton


class RolePanelMixin:

    # =====================================================
    # /ROLE-PANEL
    # =====================================================

    @app_commands.command(name="role-panel", description="Publie des boutons pour que les membres prennent des rôles.")
    @app_commands.describe(title="Titre du panneau", description="Texte sous le titre")
    @requires_permissions(manage_roles=True)
    async def role_panel(
        self,
        interaction: discord.Interaction,
        title: str,
        role1: discord.Role,
        role2: discord.Role | None = None,
        role3: discord.Role | None = None,
        role4: discord.Role | None = None,
        role5: discord.Role | None = None,
        description: str | None = None,
    ) -> None:
        roles = [role for role in (role1, role2, role3, role4, role5) if role is not None]
        me = interaction.guild.me
        blocked = [role for role in roles if role.managed or role >= me.top_role]

        if blocked:
            await interaction.response.send_message(
                "❌ Je ne peux pas donner : " + ", ".join(r.mention for r in blocked)
                + ". Place mon rôle au-dessus dans Paramètres du serveur > Rôles.",
                ephemeral=True,
            )
            return

        view = discord.ui.View(timeout=None)
        for role in roles:
            view.add_item(RoleButton(role.id, label=role.name))

        embed = discord.Embed(
            title=title,
            description=description or "Clique sur un bouton pour prendre ou rendre le rôle.",
            color=discord.Color.blurple(),
        )

        await interaction.channel.send(embed=embed, view=view)
        await audit(interaction, "role_panel.create", title=title, roles=[str(r.id) for r in roles])
        await interaction.response.send_message("✅ Panneau publié.", ephemeral=True)
