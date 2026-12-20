import discord
from discord import app_commands

from services.i18n import t
from services.resets import reset_xp
from utils.audit import audit
from utils.checks import requires_permissions


class ConfirmResetView(discord.ui.View):
    """Confirmation obligatoire (1 minute), par celui qui a lancé la commande."""

    def __init__(self, cog, author_id: int, member: discord.Member | None, language: str):
        super().__init__(timeout=60)
        self.cog, self.author_id, self.member, self.language = cog, author_id, member, language

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.author_id

    @discord.ui.button(emoji="✅", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.working"), view=None)
        text = await self.cog.reset_xp_now(interaction, self.member, self.language)
        await interaction.edit_original_response(content=text)

    @discord.ui.button(emoji="✖️", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.cancelled"), view=None)


class ResetXPCommandMixin:

    @app_commands.command(name="reset-xp", description="Remet à zéro l'XP d'un membre, ou de tout le serveur.")
    @app_commands.describe(membre="Le membre à remettre à zéro (vide : TOUT le serveur)")
    @requires_permissions(manage_guild=True)
    async def reset_xp(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        question = (t(language, "xp_reset.confirm_member", user=membre.mention) if membre
                    else t(language, "xp_reset.confirm_all"))

        view = ConfirmResetView(self, interaction.user.id, membre, language)
        await interaction.response.send_message(question, view=view, ephemeral=True)

    async def reset_xp_now(self, interaction: discord.Interaction, member: discord.Member | None, language: str) -> str:
        """Remise à zéro + retrait des rôles de niveau ; retourne le message de résultat."""
        count = await reset_xp(self.bot, interaction.guild, member.id if member else None)

        if member is not None:
            if not count:
                return t(language, "xp_reset.nothing_member", user=member.mention)
            await audit(interaction, "xp.reset", userId=str(member.id))
            return t(language, "xp_reset.done_member", user=member.mention)

        await audit(interaction, "xp.reset_all", members=count)
        return t(language, "xp_reset.done_all", count=count)
