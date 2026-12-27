"""/claim : quand un membre pourra claim de nouveau. /timers : tous ses délais d'un coup (claim, tirages /gacha,
lancers gratuits, et /daily, /roue si le module Économie est actif). Réponses visibles par soi seul."""
from datetime import datetime

import discord
from discord import app_commands

from services.i18n import t

from .claim import claim_cooldown


def when(language: str, moment: datetime | None) -> str:
    """« ✅ Disponible » ou « dans 1 heure (14:32) »"""
    if moment is None:
        return t(language, "timers.ready")
    stamp = int(moment.timestamp())
    return f"<t:{stamp}:R> (<t:{stamp}:t>)"


class GachaTimersCommand:

    async def _timers(self, guild_id: int, member: discord.abc.User) -> tuple[dict, dict]:
        options = await self.bot.guild_settings.options(guild_id, "gacha")
        timers = await self.bot.database.member_timers(guild_id, member.id, options["cooldownMinutes"],
                                                       await claim_cooldown(self.bot, guild_id, member.id))
        return timers, options

    @app_commands.command(name="claim", description="Quand pourras-tu claim un perso de nouveau ?")
    @app_commands.describe(membre="Voir le prochain claim d'un autre membre")
    async def claim(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        member = membre or interaction.user
        language = await self.bot.guild_settings.language(interaction.guild_id)
        timers, _ = await self._timers(interaction.guild_id, member)
        if timers["next_claim"] is None:
            text = t(language, "timers.claim_ready", user=member.mention)
        else:
            text = t(language, "timers.claim_next", user=member.mention, when=when(language, timers["next_claim"]))
        await interaction.response.send_message(text, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @app_commands.command(name="timers", description="Tous tes délais : claim, tirages gacha, /daily, /roue.")
    @app_commands.describe(membre="Voir les délais d'un autre membre")
    async def timers(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        guild_id, member = interaction.guild_id, membre or interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        timers, options = await self._timers(guild_id, member)
        total = options["rollsPerCooldown"]
        left = max(total - timers["used"], 0)

        embed = discord.Embed(title=t(language, "timers.title", name=member.display_name), color=0x5865F2)
        embed.add_field(name=t(language, "timers.claim"), value=when(language, timers["next_claim"]), inline=False)
        rolls = t(language, "timers.rolls_left", left=left, total=total)
        if timers["roll_reset"] is not None and left < total:
            rolls += "\n" + t(language, "timers.rolls_reset", when=when(language, timers["roll_reset"]))
        embed.add_field(name=t(language, "timers.rolls"), value=rolls, inline=False)
        if timers["tickets"]:
            embed.add_field(name=t(language, "timers.tickets"), value=str(timers["tickets"]), inline=False)

        if await self.bot.guild_settings.is_enabled(guild_id, "economy"):
            embed.add_field(name=t(language, "timers.daily"), value=when(language, timers["next_daily"]), inline=False)
            spin = when(language, timers["next_spin"])
            if timers["spins"]:
                spin += "\n" + t(language, "timers.spins", count=timers["spins"])
            embed.add_field(name=t(language, "timers.wheel"), value=spin, inline=False)
        if member.display_avatar:
            embed.set_thumbnail(url=member.display_avatar.url)
        await interaction.response.send_message(embed=embed, ephemeral=True)
