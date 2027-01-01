"""/resetdelais [membre] : rend tout de suite les tirages /gacha et le claim d'un membre, ou de tout le serveur
(aussi sur le site, onglet Remises à zéro). Les persos et les lancers gratuits restent : pas de confirmation."""
import discord
from discord import app_commands

from services.i18n import t
from services.resets import reset_timers
from utils.audit import audit
from utils.checks import requires_permissions


class GachaResetTimersCommand:

    @app_commands.command(name="reset-timers", description="Rend tout de suite les tirages gacha et le claim d'un membre, ou de tout le serveur.")
    @app_commands.describe(membre="Le membre dont les délais sont remis à zéro (vide : TOUT le serveur)")
    @requires_permissions(manage_guild=True)
    async def reset_timers(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        count = await reset_timers(self.bot, interaction.guild, membre.id if membre else None)
        if membre is not None:
            text = t(language, "gacha.timers_reset_member" if count else "gacha.timers_reset_nothing", user=membre.mention)
            await audit(interaction, "timers.reset", userId=str(membre.id))
        else:
            text = t(language, "gacha.timers_reset_all", count=count)
            await audit(interaction, "timers.reset_all", members=count)
        await interaction.response.send_message(text, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
