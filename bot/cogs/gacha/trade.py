import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from .choices import member_cards, own_cards, resolve_card
from .trade_view import TradeView


class GachaTradeCommand:

    @app_commands.command(name="trade", description="Propose un échange de persos d'anime à un membre.")
    @app_commands.describe(
        membre="Le membre avec qui échanger",
        donne="Le perso de ta collection que tu donnes",
        contre="Le perso de sa collection que tu veux (vide : c'est un cadeau)",
    )
    @app_commands.autocomplete(donne=own_cards, contre=member_cards)
    @channel_only("gacha")
    async def trade(self, interaction: discord.Interaction, membre: discord.Member, donne: str,
                    contre: str | None = None) -> None:
        guild_id, proposer = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)

        if membre.id == proposer.id or membre.bot:
            await interaction.response.send_message(t(language, "gacha.trade_invalid_member"), ephemeral=True)
            return

        given = await resolve_card(self.bot.database, guild_id, proposer.id, donne)
        taken = contre and await resolve_card(self.bot.database, guild_id, membre.id, contre)

        if given is None:
            await interaction.response.send_message(t(language, "gacha.trade_missing_own"), ephemeral=True)
            return
        if contre and not taken:
            await interaction.response.send_message(
                t(language, "gacha.trade_missing_other", name=membre.display_name), ephemeral=True
            )
            return

        view = TradeView(self.bot, guild_id, proposer, membre, given, taken or None, language)
        await interaction.response.send_message(
            content=t(language, "gacha.trade_offer", target=membre.mention, name=proposer.display_name),
            embed=view.embed(), view=view, allowed_mentions=discord.AllowedMentions(users=[membre]),
        )
        view.message = await interaction.original_response()
