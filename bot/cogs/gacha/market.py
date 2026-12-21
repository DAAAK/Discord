import discord
from discord import app_commands

from services.economy import economy_options
from services.i18n import t
from utils.checks import channel_only

from .choices import own_cards, resolve_card
from .market_core import NO_PING, BuyButton, sale_embed
from .market_view import MarketView, market_embed


async def own_sales(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    sales = await interaction.client.database.gacha_market(interaction.guild_id, current.strip(), interaction.user.id)
    return [app_commands.Choice(name=f"{s['name']} — {s['price']}"[:100], value=str(s["characterid"]))
            for s in sales[:25]]


class GachaMarketCommands:

    @app_commands.command(name="vendre", description="Met un de tes persos en vente au marché, à prix fixe.")
    @app_commands.describe(perso="Le perso de ta collection à vendre", prix="Son prix (le même perso remis en vente : nouveau prix)")
    @app_commands.autocomplete(perso=own_cards)
    @channel_only("gacha")
    async def sell(self, interaction: discord.Interaction, perso: str,
                   prix: app_commands.Range[int, 1, 1_000_000_000]) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        economy = await economy_options(self.bot, interaction.guild_id)
        card = economy and await resolve_card(self.bot.database, interaction.guild_id, interaction.user.id, perso)
        if economy is None or not card:
            key = "economy.disabled" if economy is None else "market.not_yours"
            await interaction.response.send_message(t(language, key), ephemeral=True)
            return

        await self.bot.database.sell_gacha_card(interaction.guild_id, interaction.user.id, card["characterid"], prix)
        await interaction.response.send_message(
            embed=sale_embed(card, prix, interaction.user.id, economy, language),
            view=BuyButton.view(card["characterid"], prix), allowed_mentions=NO_PING)

    @app_commands.command(name="annuler-vente", description="Retire un de tes persos du marché.")
    @app_commands.describe(perso="Le perso que tu ne veux plus vendre")
    @app_commands.autocomplete(perso=own_sales)
    @channel_only("gacha")
    async def cancel_sale(self, interaction: discord.Interaction, perso: str) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        done = perso.isdigit() and await self.bot.database.cancel_gacha_sale(
            interaction.guild_id, interaction.user.id, int(perso))
        await interaction.response.send_message(t(language, "market.cancelled" if done else "market.not_listed"),
                                                ephemeral=True)

    @app_commands.command(name="marche", description="Les persos en vente sur le serveur : achète en un clic.")
    @app_commands.describe(recherche="Un nom de perso ou d'anime (vide : toutes les ventes)")
    @channel_only("gacha")
    async def market(self, interaction: discord.Interaction, recherche: str | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        economy = await economy_options(self.bot, interaction.guild_id)
        if economy is None:
            await interaction.response.send_message(t(language, "economy.disabled"), ephemeral=True)
            return
        sales = await self.bot.database.gacha_market(interaction.guild_id, (recherche or "").strip())
        view = MarketView(sales, economy, language)
        await interaction.response.send_message(embed=market_embed(sales, 0, economy, language), view=view,
                                                allowed_mentions=NO_PING)
        view.message = await interaction.original_response()
