"""/trade membre [donne] [contre] [pieces] : ouvre en privé le choix des persos de l'échange (trade_builder.py),
autant que voulu de chaque côté ; donne et contre cochent déjà un perso."""
import discord
from discord import app_commands

from services.economy import coins, economy_options
from services.i18n import t
from utils.checks import channel_only

from .choices import member_cards, own_cards, resolve_card
from .trade_builder import TradeBuilder


class GachaTradeCommand:

    @app_commands.command(name="trade", description="Propose un échange de persos d'anime à un membre.")
    @app_commands.describe(
        membre="Le membre avec qui échanger",
        donne="Un perso de ta collection que tu donnes (tu pourras en cocher d'autres)",
        contre="Un perso de sa collection que tu veux (tu pourras en cocher d'autres)",
        pieces="Pièces que tu donnes en plus (ou à la place d'un perso)",
    )
    @app_commands.autocomplete(donne=own_cards, contre=member_cards)
    @channel_only("gacha")
    async def trade(self, interaction: discord.Interaction, membre: discord.Member, donne: str | None = None,
                    contre: str | None = None, pieces: app_commands.Range[int, 1, 1_000_000_000] | None = None) -> None:
        guild_id, proposer = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)

        if membre.id == proposer.id or membre.bot:
            await interaction.response.send_message(t(language, "gacha.trade_invalid_member"), ephemeral=True)
            return

        given = donne and await resolve_card(self.bot.database, guild_id, proposer.id, donne)
        taken = contre and await resolve_card(self.bot.database, guild_id, membre.id, contre)
        error = await self._trade_error(interaction, language, membre, donne, given, contre, taken, pieces)

        if error:
            await interaction.response.send_message(error, ephemeral=True)
            return

        options = await economy_options(self.bot, guild_id) if pieces else None
        database = self.bot.database
        sides = (await database.get_gacha_collection(guild_id, proposer.id),
                 await database.get_gacha_collection(guild_id, membre.id))
        if not sides[0] and not pieces:  # rien à donner : il faudrait au moins des pièces
            await interaction.response.send_message(t(language, "gacha.trade_nothing_offered"), ephemeral=True)
            return
        chosen = ({given["characterid"]} if given else set(), {taken["characterid"]} if taken else set())
        view = TradeBuilder(self.bot, proposer, membre, sides, chosen, language, pieces or 0,
                            coins(pieces, options) if pieces else None)
        await interaction.response.send_message(view.content(), view=view, ephemeral=True)

    async def _trade_error(self, interaction, language, membre, donne, given, contre, taken, pieces) -> str | None:
        """Message expliquant pourquoi l'échange est impossible, ou None."""
        if donne and not given:
            return t(language, "gacha.trade_missing_own")
        if contre and not taken:
            return t(language, "gacha.trade_missing_other", name=membre.display_name)
        if not pieces:
            return None

        options = await economy_options(self.bot, interaction.guild_id)
        if options is None:
            return t(language, "economy.disabled")
        balance = await self.bot.database.get_balance(interaction.guild_id, interaction.user.id)
        if balance < pieces:
            return t(language, "economy.not_enough", balance=coins(balance, options))
        return None
