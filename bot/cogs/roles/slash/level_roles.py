import discord
from discord import app_commands

from utils.audit import audit
from utils.checks import requires_permissions


class LevelRolesMixin:

    # =====================================================
    # /LEVEL-ROLE-ADD · /LEVEL-ROLE-REMOVE · /LEVEL-ROLES
    # =====================================================

    @app_commands.command(name="level-role-add", description="Donne un rôle quand un membre atteint un niveau.")
    @app_commands.describe(level="Niveau à atteindre", role="Rôle à donner")
    @requires_permissions(manage_roles=True)
    async def level_role_add(
        self, interaction: discord.Interaction, level: app_commands.Range[int, 1, 1000], role: discord.Role
    ) -> None:
        me = interaction.guild.me

        if role.managed or role >= me.top_role:
            await interaction.response.send_message(
                f"❌ Je ne peux pas donner {role.mention} : place mon rôle au-dessus dans "
                "Paramètres du serveur > Rôles.",
                ephemeral=True,
            )
            return

        await self.bot.database.set_level_role(interaction.guild_id, level, role.id)
        await audit(interaction, "level_role.set", level=level, role=str(role.id))

        await interaction.response.send_message(
            f"✅ Niveau **{level}** → {role.mention}.", ephemeral=True
        )

    @app_commands.command(name="level-role-remove", description="Retire la récompense d'un niveau.")
    @app_commands.describe(level="Niveau dont on retire la récompense")
    @requires_permissions(manage_roles=True)
    async def level_role_remove(self, interaction: discord.Interaction, level: int) -> None:
        deleted = await self.bot.database.delete_level_role(interaction.guild_id, level)

        if deleted:
            await audit(interaction, "level_role.delete", level=level)

        await interaction.response.send_message(
            f"🗑️ Récompense du niveau **{level}** retirée." if deleted else "❌ Aucune récompense à ce niveau.",
            ephemeral=True,
        )

    @app_commands.command(name="level-roles", description="Liste les rôles donnés selon le niveau.")
    async def level_roles(self, interaction: discord.Interaction) -> None:
        rewards = await self.bot.database.get_level_roles(interaction.guild_id)

        lines = [f"Niveau **{level}** → <@&{role_id}>" for level, role_id in rewards]

        embed = discord.Embed(
            title="🏅 Récompenses de niveau",
            description="\n".join(lines) or "*Aucune récompense. Ajoute-en avec `/paliers ajouter`.*",
            color=discord.Color.gold(),
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)
