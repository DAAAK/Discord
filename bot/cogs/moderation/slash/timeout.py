from datetime import timedelta

import discord
from discord import app_commands

from services.modlog import log_embed, send_log
from utils.checks import requires_permissions

DURATIONS = {"5 minutes": 5, "1 heure": 60, "1 jour": 1440, "1 semaine": 10080}


class TimeoutCommandsMixin:

    # =====================================================
    # /TIMEOUT · /UNTIMEOUT
    # =====================================================

    @app_commands.command(name="timeout", description="Exclut temporairement un membre (il ne peut plus parler).")
    @app_commands.describe(user="Membre", duration="Durée", reason="Raison")
    @app_commands.choices(duration=[app_commands.Choice(name=n, value=v) for n, v in DURATIONS.items()])
    @requires_permissions(moderate_members=True)
    async def timeout(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        duration: app_commands.Choice[int],
        reason: str | None = None,
    ) -> None:
        if user.id == interaction.user.id or user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Impossible d'exclure ce membre.", ephemeral=True)
            return

        try:
            await user.timeout(timedelta(minutes=duration.value), reason=reason or f"Par {interaction.user}")
        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ Je ne peux pas l'exclure : permission « Exclure temporairement » ou hiérarchie des rôles.",
                ephemeral=True,
            )
            return

        await send_log(self.bot, interaction.guild, log_embed(
            "⏳ Exclusion temporaire", discord.Color.orange(),
            membre=f"{user.mention} ({user.id})", modérateur=interaction.user.mention,
            durée=duration.name, raison=reason or "Aucune raison",
        ))

        await interaction.response.send_message(
            f"⏳ {user.mention} exclu pour {duration.name}.", ephemeral=True
        )

    @app_commands.command(name="untimeout", description="Lève l'exclusion temporaire d'un membre.")
    @app_commands.describe(user="Membre")
    @requires_permissions(moderate_members=True)
    async def untimeout(self, interaction: discord.Interaction, user: discord.Member) -> None:
        try:
            await user.timeout(None, reason=f"Par {interaction.user}")
        except discord.Forbidden:
            await interaction.response.send_message("❌ Je ne peux pas modifier ce membre.", ephemeral=True)
            return

        await send_log(self.bot, interaction.guild, log_embed(
            "✅ Exclusion levée", discord.Color.green(), membre=user.mention, modérateur=interaction.user.mention,
        ))

        await interaction.response.send_message(f"✅ {user.mention} peut de nouveau parler.", ephemeral=True)
