"""/trade membre : ouvre en privé tout l'échange (trade_builder.py) : les persos donnés et voulus, autant que voulu
de chaque côté, et des pièces (bouton 💰, économie activée)."""
import discord
from discord import app_commands

from services.economy import economy_options
from services.i18n import t
from utils.checks import channel_only

from .trade_builder import TradeBuilder


class GachaTradeCommand:

    @app_commands.command(name="trade", description="Propose un échange de persos d'anime à un membre.")
    @app_commands.describe(membre="Le membre avec qui échanger")
    @channel_only("gacha")
    async def trade(self, interaction: discord.Interaction, membre: discord.Member) -> None:
        guild_id, proposer = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)

        if membre.id == proposer.id or membre.bot:
            await interaction.response.send_message(t(language, "gacha.trade_invalid_member"), ephemeral=True)
            return

        database, economy = self.bot.database, await economy_options(self.bot, guild_id)
        sides = (await database.get_gacha_collection(guild_id, proposer.id),
                 await database.get_gacha_collection(guild_id, membre.id))
        if not sides[0] and economy is None:  # ni perso ni pièces à donner
            await interaction.response.send_message(t(language, "gacha.trade_nothing_offered"), ephemeral=True)
            return

        view = TradeBuilder(self.bot, proposer, membre, sides, language, economy)
        await interaction.response.send_message(view.content(), view=view, ephemeral=True)
