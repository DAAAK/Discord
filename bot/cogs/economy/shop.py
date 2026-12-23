import discord
from discord import app_commands

from services.economy import coins
from services.i18n import t

from .describe import describe
from .shop_pick import find_item, item_choices, pick_item


def item_line(item: dict, options: dict, language: str) -> str:
    """« **VIP** — 500 🪙 · rôle @VIP pendant 24 h · 3 en stock »"""
    details = [describe(item, language)]
    if item["stock"] is not None:
        details.append(t(language, "economy.item_stock", count=item["stock"]))
    text = f"**{item['name']}** — {coins(item['price'], options)}\n{' · '.join(details)}"
    return text + (f"\n*{item['description']}*" if item["description"] else "")


class ShopView(discord.ui.View):
    """Menu d'achat sous /shop (visible seulement par celui qui l'ouvre) : chacun achète pour lui-même,
    ou, avec offrir_a, pour ce membre. Les achats, eux, restent annoncés dans le salon."""

    def __init__(self, cog, items: list[dict], options: dict, language: str,
                 recipient: discord.Member | None = None):
        super().__init__(timeout=300)
        self.cog, self.language, self.recipient = cog, language, recipient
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
        await pick_item(self.cog, interaction, item, self.language, self.recipient)

    async def on_timeout(self) -> None:
        if self.message is not None:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass


class ShopCommand:

    @app_commands.command(name="shop", description="Affiche la boutique du serveur et achète avec tes pièces.")
    @app_commands.describe(article="L'article à acheter tout de suite (sinon la boutique s'affiche, pour toi seul)",
                           offrir_a="Offre l'article choisi à ce membre (c'est toi qui paies)")
    @app_commands.autocomplete(article=item_choices)
    async def shop(self, interaction: discord.Interaction, article: str | None = None,
                   offrir_a: discord.Member | None = None) -> None:
        guild_id = interaction.guild_id
        language = await self.bot.guild_settings.language(guild_id)
        options = await self.bot.guild_settings.options(guild_id, "economy")
        recipient = offrir_a if offrir_a and offrir_a.id != interaction.user.id else None

        if recipient is not None and recipient.bot:
            await interaction.response.send_message(t(language, "economy.pay_invalid"), ephemeral=True)
            return

        items = await self.bot.database.get_shop_items(guild_id)
        if article:  # achat direct : rien à réafficher
            item = find_item(items, article)
            if item is None:
                await interaction.response.send_message(t(language, "economy.shop_missing"), ephemeral=True)
            else:
                await pick_item(self, interaction, item, language, recipient)
            return
        balance = await self.bot.database.get_balance(guild_id, interaction.user.id)
        title = t(language, "economy.shop_gift_title", name=recipient.display_name) if recipient \
            else t(language, "economy.shop_title", name=interaction.guild.name)

        embed = discord.Embed(title=title, color=0xF1C40F)
        embed.description = "\n\n".join(item_line(item, options, language) for item in items[:25]) \
            or t(language, "economy.shop_empty")
        embed.set_footer(text=t(language, "economy.shop_footer", balance=coins(balance, options)))

        if not items:  # la boutique n'est visible que par celui qui la demande : pas de spam dans le salon
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        view = ShopView(self, items, options, language, recipient)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        view.message = await interaction.original_response()
