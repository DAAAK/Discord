"""/marche : les ventes en pages de 10, un menu pour acheter (avec confirmation)."""
import discord

from services.economy import coins
from services.i18n import t

from .market_core import buy
from .rarity import BY_KEY

PAGE_SIZE = 10


def market_embed(sales: list[dict], page: int, economy: dict, language: str) -> discord.Embed:
    embed = discord.Embed(title=t(language, "market.title"), color=0x2ECC71)
    shown = sales[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
    embed.description = "\n".join(
        f"{BY_KEY[s['rarity']].emoji} **{s['name']}** — {s['anime'] or '?'} · **{coins(s['price'], economy)}** · <@{s['sellerid']}>"
        for s in shown) or t(language, "market.empty")
    pages = max(1, -(-len(sales) // PAGE_SIZE))
    embed.set_footer(text=t(language, "market.footer", count=len(sales)) + f" • {page + 1}/{pages}")
    return embed


class ConfirmBuy(discord.ui.View):
    def __init__(self, sale: dict, economy: dict, language: str):
        super().__init__(timeout=120)
        self.sale = sale
        self.confirm.label = t(language, "market.confirm", name=sale["name"], price=coins(sale["price"], economy))[:80]

    @discord.ui.button(emoji="🛒", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        _ok, text = await buy(interaction.client, interaction.guild, interaction.user, self.sale["characterid"],
                              self.sale["price"], interaction.channel)
        await interaction.response.edit_message(content=text, view=None, allowed_mentions=discord.AllowedMentions.none())


class MarketView(discord.ui.View):
    def __init__(self, sales: list[dict], economy: dict, language: str):
        super().__init__(timeout=300)
        self.sales, self.economy, self.language, self.page = sales, economy, language, 0
        self.message: discord.Message | None = None
        self._refresh()

    def _refresh(self) -> None:
        shown = self.sales[self.page * PAGE_SIZE:(self.page + 1) * PAGE_SIZE]
        self.pick.options = [discord.SelectOption(
            label=f"{s['name']} — {coins(s['price'], self.economy)}"[:100], value=str(s["characterid"]),
            emoji=BY_KEY[s["rarity"]].emoji) for s in shown] or [discord.SelectOption(label="—", value="0")]
        self.pick.disabled = not shown
        self.pick.placeholder = t(self.language, "market.pick")
        self.previous.disabled = self.page == 0
        self.next.disabled = (self.page + 1) * PAGE_SIZE >= len(self.sales)

    @discord.ui.select()
    async def pick(self, interaction: discord.Interaction, select: discord.ui.Select) -> None:
        sale = next((s for s in self.sales if str(s["characterid"]) == select.values[0]), None)
        if sale is None:
            await interaction.response.defer()
            return
        await interaction.response.send_message(view=ConfirmBuy(sale, self.economy, self.language), ephemeral=True)

    async def _show(self, interaction: discord.Interaction, step: int) -> None:
        self.page += step
        self._refresh()
        await interaction.response.edit_message(embed=market_embed(self.sales, self.page, self.economy, self.language),
                                                view=self)

    @discord.ui.button(emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, -1)

    @discord.ui.button(emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, 1)

    async def on_timeout(self) -> None:
        if self.message is not None:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass
