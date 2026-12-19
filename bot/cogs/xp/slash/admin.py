import discord
from discord import app_commands

from services.xp.rewards import apply_level_roles
from utils.checks import requires_permissions


class AdminXPCommandsMixin:

    @app_commands.command(name="add-xp", description="Ajoute de l'XP à un utilisateur.")
    @app_commands.describe(
        user="Utilisateur auquel ajouter de l'XP", amount="Quantité d'XP à ajouter"
    )
    @requires_permissions(manage_guild=True)
    async def add_xp(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        amount: app_commands.Range[int, 1, 1_000_000],
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        old_xp = await self.database.get_user_xp(interaction.guild_id, user.id)

        old_level = await self.database.get_user_level(interaction.guild_id, user.id)

        leveled_up, new_level, new_xp = await self.database.add_xp(
            interaction.guild_id, user.id, user.display_name, amount
        )

        embed = discord.Embed(title="⭐ XP ajouté", color=discord.Color.green())

        embed.set_thumbnail(url=user.display_avatar.url)

        embed.add_field(name="Utilisateur", value=user.mention, inline=False)

        embed.add_field(name="XP", value=f"{old_xp:,} → **{new_xp:,}**", inline=True)

        embed.add_field(name="Ajout", value=f"+{amount:,} XP", inline=True)

        embed.add_field(
            name="Niveau", value=f"{old_level} → **{new_level}**", inline=True
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

        if leveled_up:
            await self.bot.xp_service.send_level_up(user, new_level, new_xp)

    @app_commands.command(
        name="update-xp", description="Définit l'XP total d'un utilisateur."
    )
    @app_commands.describe(
        user="Utilisateur à modifier", xp="Nouvelle quantité totale d'XP"
    )
    @requires_permissions(manage_guild=True)
    async def update_xp(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        xp: app_commands.Range[int, 0, 1_000_000],
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        old_xp = await self.database.get_user_xp(interaction.guild_id, user.id)

        old_level = await self.database.get_user_level(interaction.guild_id, user.id)

        new_xp, new_level = await self.database.set_user_xp(
            interaction.guild_id, user.id, user.display_name, xp
        )

        await apply_level_roles(user, new_level, self.database, self.bot.guild_settings)

        embed = discord.Embed(title="🛠️ XP modifié", color=discord.Color.orange())

        embed.set_thumbnail(url=user.display_avatar.url)

        embed.add_field(name="Utilisateur", value=user.mention, inline=False)

        embed.add_field(
            name="XP", value=(f"{old_xp:,} → " f"**{new_xp:,}**"), inline=True
        )

        embed.add_field(
            name="Niveau", value=(f"{old_level} → " f"**{new_level}**"), inline=True
        )

        await interaction.followup.send(embed=embed, ephemeral=True)
