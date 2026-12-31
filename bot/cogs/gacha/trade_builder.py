"""/trade, en privé pour l'auteur (5 min) : il coche dans deux menus les persos qu'il donne et ceux qu'il veut
(25 par page, ◀ ▶ au-delà, aucune limite), ajoute des pièces (💰, trade_coins.py), puis 📨 envoie la proposition
publique (trade_view.py)."""
import discord

from services.economy import coins
from services.i18n import t

from .rarity import BY_KEY
from .trade_coins import CoinsModal
from .trade_view import TradeView, cards_text

PAGE = 25  # choix d'un menu Discord au plus


class TradeBuilder(discord.ui.View):

    def __init__(self, bot, proposer, target, sides: tuple[list[dict], list[dict]], language: str,
                 economy: dict | None = None):
        super().__init__(timeout=300)
        self.bot, self.proposer, self.target, self.language = bot, proposer, target, language
        self.sides, self.chosen, self.pages = sides, (set(), set()), [0, 0]  # [0] : ses persos donnés, [1] : voulus
        self.economy, self.coins = economy, 0  # économie désactivée : pas de 💰
        self._build()

    @property
    def coins_text(self) -> str | None:
        return coins(self.coins, self.economy) if self.coins else None

    def picked(self, side: int) -> list[dict]:
        return [card for card in self.sides[side] if card["characterid"] in self.chosen[side]]

    def content(self) -> str:
        names = (self.proposer.display_name, self.target.display_name)
        gives = cards_text(self.picked(0), self.language, self.coins_text)
        return "\n\n".join([t(self.language, "gacha.trade_builder", name=self.target.display_name),
                            f"**{t(self.language, 'gacha.trade_gives', name=names[0])}**\n{gives}",
                            f"**{t(self.language, 'gacha.trade_gives', name=names[1])}**\n"
                            + cards_text(self.picked(1), self.language)])

    def _build(self) -> None:
        self.clear_items()
        for side, key in ((0, "gacha.trade_pick_give"), (1, "gacha.trade_pick_take")):
            cards, count = self.sides[side], -(-len(self.sides[side]) // PAGE)
            if not cards:
                continue
            shown = cards[self.pages[side] * PAGE:(self.pages[side] + 1) * PAGE]
            options = [discord.SelectOption(label=card["name"][:100], value=str(card["characterid"]),
                                            emoji=BY_KEY[card["rarity"]].emoji, description=(card["anime"] or "?")[:100],
                                            default=card["characterid"] in self.chosen[side]) for card in shown]
            placeholder = t(self.language, key, name=self.target.display_name)
            menu = discord.ui.Select(placeholder=(placeholder + (f" · {self.pages[side] + 1}/{count}" if count > 1 else ""))[:150],
                                     options=options, min_values=0, max_values=len(options), row=side * 2)
            menu.callback = lambda interaction, side=side, shown=shown: self._select(interaction, side, shown)
            self.add_item(menu)
            if count > 1:
                for emoji, step, off in (("◀️", -1, self.pages[side] == 0), ("▶️", 1, self.pages[side] >= count - 1)):
                    self._button(emoji, discord.ButtonStyle.secondary, off, side * 2 + 1,
                                 lambda interaction, side=side, step=step: self._turn(interaction, side, step))
        if self.economy is not None:
            self._button("💰", discord.ButtonStyle.primary, False, 4, self._ask_coins)
        self._button("📨", discord.ButtonStyle.success, not (self.chosen[0] or self.coins), 4, self._send)
        self._button("✖️", discord.ButtonStyle.secondary, False, 4, self._cancel)

    def _button(self, emoji: str, style, disabled: bool, row: int, callback) -> None:
        button = discord.ui.Button(emoji=emoji, style=style, disabled=disabled, row=row)
        button.callback = callback
        self.add_item(button)

    async def _refresh(self, interaction: discord.Interaction) -> None:
        self._build()
        await interaction.response.edit_message(content=self.content(), view=self)

    async def _select(self, interaction: discord.Interaction, side: int, shown: list[dict]) -> None:
        on_page = {card["characterid"] for card in shown}
        self.chosen[side].difference_update(on_page)  # la page affichée est remplacée par ce qui est coché
        self.chosen[side].update(int(value) for value in interaction.data.get("values", []))
        await self._refresh(interaction)

    async def _turn(self, interaction: discord.Interaction, side: int, step: int) -> None:
        self.pages[side] += step
        await self._refresh(interaction)

    async def _ask_coins(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(CoinsModal(self))

    async def _send(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "gacha.trade_sent"), view=None)
        view = TradeView(self.bot, interaction.guild_id, self.proposer, self.target, self.picked(0), self.picked(1),
                         self.language, self.coins_text, self.coins)
        view.message = await interaction.followup.send(
            content=t(self.language, "gacha.trade_offer", target=self.target.mention, name=self.proposer.display_name),
            embed=view.embed(), view=view, allowed_mentions=discord.AllowedMentions(users=[self.target]), wait=True)

    async def _cancel(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "gacha.trade_cancelled"), view=None)
