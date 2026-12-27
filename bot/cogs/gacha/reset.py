"""/resetgacha [membre] : remet à zéro la collection gacha d'un membre, ou de tout le serveur (aussi sur le site,
onglet Remises à zéro). Les persos redeviennent libres ; les pièces et l'XP déjà gagnées restent."""
import discord
from discord import app_commands

from services.i18n import t
from services.resets import reset_gacha
from utils.audit import audit
from utils.checks import requires_permissions


class ConfirmGachaReset(discord.ui.View):
    """Confirmation obligatoire (1 minute), par celui qui a lancé la commande."""

    def __init__(self, bot, author_id: int, member: discord.Member | None, language: str):
        super().__init__(timeout=60)
        self.bot, self.author_id, self.member, self.language = bot, author_id, member, language

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.author_id

    @discord.ui.button(emoji="✅", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.working"), view=None)
        member, language = self.member, self.language
        count = await reset_gacha(self.bot, interaction.guild, member.id if member else None)

        if member is not None:
            text = t(language, "gacha.reset_done_member" if count else "gacha.reset_nothing", user=member.mention)
            await audit(interaction, "gacha.reset", userId=str(member.id))
        else:
            text = t(language, "gacha.reset_done_all", count=count)
            await audit(interaction, "gacha.reset_all", members=count)
        await interaction.edit_original_response(content=text)

    @discord.ui.button(emoji="✖️", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.cancelled"), view=None)


class GachaResetCommand:

    @app_commands.command(name="reset-gacha", description="Remet à zéro la collection gacha d'un membre, ou de tout le serveur.")
    @app_commands.describe(membre="Le membre à remettre à zéro (vide : TOUT le serveur)")
    @requires_permissions(manage_guild=True)
    async def reset_gacha(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        question = (t(language, "gacha.reset_confirm_member", user=membre.mention) if membre
                    else t(language, "gacha.reset_confirm_all"))
        view = ConfirmGachaReset(self.bot, interaction.user.id, membre, language)
        await interaction.response.send_message(question, view=view, ephemeral=True)
