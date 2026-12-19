import discord
from discord import app_commands

from services.economy import coins
from services.i18n import t

from .effects import ASKS_INPUT, describe
from .modals import PerkModal
from .purchase import buy_item


def item_line(item: dict, options: dict, language: str) -> str:
    """« **VIP** — 500 🪙 · rôle @VIP pendant 24 h · 3 en stock »"""
    details = [describe(item, language)]
    if item["stock"] is not None:
        details.append(t(language, "economy.item_stock", count=item["stock"]))
    text = f"**{item['name']}** — {coins(item['price'], options)}\n{' · '.join(details)}"
    return text + (f"\n*{item['description']}*" if item["description"] else "")


class ShopView(discord.ui.View):
    """Menu d'achat sous /shop : chacun achète pour lui-même."""

    def __init__(self, cog, items: list[dict], options: dict, language: str):
        super().__init__(timeout=300)
        self.cog, self.language = cog, language
        self.items = {item["id"]: item for item in items}
        select = discord.ui.Select(placeholder=t(language, "economy.shop_pick"), options=[
            discord.SelectOption(label=item["name"][:100], value=str(item["id"]),
                                 description=coins(item["price"], options)[:100])
            for item in items[:25]
        ])
        select.callback = self._buy
        self.select = select
        self.add_item(select)
        self.message: discord.Message | None = None

    async def _buy(self, interaction: discord.Interaction) -> None:
        item = self.items[int(self.select.values[0])]
        if item["kind"] in ASKS_INPUT:  # couleur ou crime à écrire d'abord : payé à la validation
            await interaction.response.send_modal(PerkModal(self.cog, item, self.language))
            return
        await buy_item(self.cog, interaction, item["id"])

    async def on_timeout(self) -> None:
        if self.message is not None:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass


class ShopCommand:

    @app_commands.command(name="shop", description="Affiche la boutique du serveur et achète avec tes pièces.")
    async def shop(self, interaction: discord.Interaction) -> None:
        guild_id = interaction.guild_id
        language = await self.bot.guild_settings.language(guild_id)
        options = await self.bot.guild_settings.options(guild_id, "economy")
        items = await self.bot.database.get_shop_items(guild_id)
        balance = await self.bot.database.get_balance(guild_id, interaction.user.id)

        embed = discord.Embed(title=t(language, "economy.shop_title", name=interaction.guild.name), color=0xF1C40F)
        embed.description = "\n\n".join(item_line(item, options, language) for item in items[:25]) \
            or t(language, "economy.shop_empty")
        embed.set_footer(text=t(language, "economy.shop_footer", balance=coins(balance, options)))

        if not items:
            await interaction.response.send_message(embed=embed)
            return

        view = ShopView(self, items, options, language)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
