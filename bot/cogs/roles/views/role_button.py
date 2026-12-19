import re

import discord

# Format partagé avec le site (web/api) : il crée des panneaux avec les mêmes boutons.
CUSTOM_ID = "rolepanel:{role_id}"


class RoleButton(discord.ui.DynamicItem[discord.ui.Button], template=r"rolepanel:(?P<role_id>\d+)"):
    """Bouton « prendre / rendre un rôle ». L'ID du rôle est dans le bouton : marche après un redémarrage."""

    def __init__(self, role_id: int, label: str | None = None, emoji: str | None = None):
        super().__init__(
            discord.ui.Button(
                label=label,
                emoji=emoji,
                style=discord.ButtonStyle.secondary,
                custom_id=CUSTOM_ID.format(role_id=role_id),
            )
        )
        self.role_id = role_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match: re.Match[str], /):
        return cls(int(match["role_id"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        guild, member = interaction.guild, interaction.user
        role = guild.get_role(self.role_id) if guild else None

        if role is None or not isinstance(member, discord.Member):
            await interaction.response.send_message("❌ Ce rôle n'existe plus.", ephemeral=True)
            return

        if not await interaction.client.guild_settings.is_enabled(guild.id, "roles"):
            await interaction.response.send_message("❌ Le module Rôles est désactivé.", ephemeral=True)
            return

        try:
            if role in member.roles:
                await member.remove_roles(role, reason="Rôle en libre-service")
                message = f"➖ Rôle {role.mention} retiré."
            else:
                await member.add_roles(role, reason="Rôle en libre-service")
                message = f"➕ Rôle {role.mention} ajouté."
        except discord.Forbidden:
            message = "❌ Je ne peux pas gérer ce rôle (il est au-dessus du mien ?)."

        await interaction.response.send_message(message, ephemeral=True)
