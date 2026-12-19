import discord
from discord import app_commands

from services.modlog import log_embed, send_log
from utils.checks import requires_permissions


class WarnCommandsMixin:

    # =====================================================
    # /WARN · /WARNINGS · /CLEAR-WARNINGS
    # =====================================================

    @app_commands.command(name="warn", description="Avertit un membre (gardé dans son historique).")
    @app_commands.describe(user="Membre à avertir", reason="Raison de l'avertissement")
    @requires_permissions(moderate_members=True)
    async def warn(self, interaction: discord.Interaction, user: discord.Member, reason: str) -> None:
        if user.bot or user.id == interaction.user.id:
            await interaction.response.send_message("❌ Impossible d'avertir ce membre.", ephemeral=True)
            return

        total = await self.bot.database.add_warning(interaction.guild_id, user.id, interaction.user.id, reason)

        try:
            await user.send(f"⚠️ Tu as reçu un avertissement sur **{interaction.guild.name}** : {reason}")
        except discord.HTTPException:
            pass  # messages privés fermés

        await send_log(self.bot, interaction.guild, log_embed(
            "⚠️ Avertissement", discord.Color.yellow(),
            membre=f"{user.mention} ({user.id})", modérateur=interaction.user.mention,
            raison=reason, total=f"{total} avertissement(s)",
        ))

        await interaction.response.send_message(
            f"⚠️ {user.mention} averti ({total} au total). Raison : {reason}", ephemeral=True
        )

    @app_commands.command(name="warnings", description="Affiche les avertissements d'un membre.")
    @app_commands.describe(user="Membre")
    @requires_permissions(moderate_members=True)
    async def warnings(self, interaction: discord.Interaction, user: discord.Member) -> None:
        rows = await self.bot.database.get_warnings(interaction.guild_id, user.id)

        lines = [
            f"**#{row['id']}** · <t:{int(row['createdat'].timestamp())}:d> · par <@{row['moderatorid']}>\n└ {row['reason']}"
            for row in rows[:15]
        ]

        embed = discord.Embed(
            title=f"⚠️ Avertissements — {user.display_name}",
            description="\n".join(lines) or "*Aucun avertissement.*",
            color=discord.Color.yellow(),
        )
        embed.set_footer(text=f"{len(rows)} au total")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="clear-warnings", description="Efface les avertissements d'un membre.")
    @app_commands.describe(user="Membre")
    @requires_permissions(moderate_members=True)
    async def clear_warnings(self, interaction: discord.Interaction, user: discord.Member) -> None:
        count = await self.bot.database.clear_warnings(interaction.guild_id, user.id)

        if count:
            await send_log(self.bot, interaction.guild, log_embed(
                "🧹 Avertissements effacés", discord.Color.light_grey(),
                membre=user.mention, modérateur=interaction.user.mention, nombre=str(count),
            ))

        await interaction.response.send_message(
            f"🧹 {count} avertissement(s) effacé(s) pour {user.mention}.", ephemeral=True
        )
