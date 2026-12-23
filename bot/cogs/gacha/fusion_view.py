"""Confirmation privée de /fusion (3 min). Avec plus de 5 persos de la rareté, un menu permet de choisir
lesquels fondre (25 par page, ◀ ▶ au-delà) ; les 5 moins populaires sont choisis au départ."""
import discord

from services.i18n import t

from .fusion_rules import FUSION_COST, fuse, upgrade
from .rarity import Rarity

PAGE = 25  # choix d'un menu Discord au plus


class FusionView(discord.ui.View):

    def __init__(self, cog, source: Rarity, cards: list[dict], language: str):
        super().__init__(timeout=180)
        self.cog, self.source, self.cards, self.language = cog, source, cards, language
        self.chosen = [card["characterid"] for card in cards[:FUSION_COST]]
        self.page, self.warning = 0, False
        self.pages = (len(cards) - 1) // PAGE + 1
        self._build()

    def picked(self) -> list[dict]:
        return [card for card in self.cards if card["characterid"] in self.chosen]

    def content(self) -> str:
        source, language = self.source, self.language
        names = "\n".join(f"• {card['name']} — *{card['anime'] or '?'}*" for card in self.picked())
        text = t(language, "gacha.fusion_confirm", cost=FUSION_COST, rarity=source.name(language),
                 target=upgrade(source).name(language), names=names or "—")
        if len(self.cards) > FUSION_COST:
            text += "\n\n" + t(language, "gacha.fusion_pick", cost=FUSION_COST, count=len(self.chosen), total=len(self.cards))
        if self.warning:
            text += "\n" + t(language, "gacha.fusion_too_many", cost=FUSION_COST)
        return text

    def _build(self) -> None:
        self.clear_items()
        if len(self.cards) > FUSION_COST:
            page_cards = self.cards[self.page * PAGE:(self.page + 1) * PAGE]
            options = [discord.SelectOption(label=card["name"][:100], value=str(card["characterid"]),
                                            description=f"#{card['popularityrank']} — {card['anime'] or '?'}"[:100],
                                            default=card["characterid"] in self.chosen)
                       for card in page_cards]
            placeholder = t(self.language, "gacha.fusion_placeholder", cost=FUSION_COST)
            if self.pages > 1:
                placeholder += f" · {self.page + 1}/{self.pages}"
            menu = discord.ui.Select(placeholder=placeholder[:150], options=options, min_values=0,
                                     max_values=min(FUSION_COST, len(options)), row=0)
            menu.callback = self._select
            self.add_item(menu)
            if self.pages > 1:
                self._button("◀️", discord.ButtonStyle.secondary, self.page == 0, lambda i: self._turn(i, -1), 1)
                self._button("▶️", discord.ButtonStyle.secondary, self.page >= self.pages - 1, lambda i: self._turn(i, 1), 1)
        self._button("🔥", discord.ButtonStyle.danger, len(self.chosen) != FUSION_COST, self._confirm, 2)
        self._button("✖️", discord.ButtonStyle.secondary, False, self._cancel, 2)

    def _button(self, emoji: str, style, disabled: bool, callback, row: int) -> None:
        button = discord.ui.Button(emoji=emoji, style=style, disabled=disabled, row=row)
        button.callback = callback
        self.add_item(button)

    async def _refresh(self, interaction: discord.Interaction) -> None:
        self._build()
        await interaction.response.edit_message(content=self.content(), view=self)

    async def _select(self, interaction: discord.Interaction) -> None:
        on_page = {card["characterid"] for card in self.cards[self.page * PAGE:(self.page + 1) * PAGE]}
        selected = [int(value) for value in interaction.data.get("values", [])]
        chosen = [cid for cid in self.chosen if cid not in on_page] + selected
        self.warning = len(chosen) > FUSION_COST
        if not self.warning:
            self.chosen = chosen
        await self._refresh(interaction)

    async def _turn(self, interaction: discord.Interaction, step: int) -> None:
        self.page = max(0, min(self.pages - 1, self.page + step))
        self.warning = False
        await self._refresh(interaction)

    async def _confirm(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.working"), view=None)
        await fuse(self.cog, interaction, self.source, self.picked(), self.language)

    async def _cancel(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.cancelled"), view=None)
