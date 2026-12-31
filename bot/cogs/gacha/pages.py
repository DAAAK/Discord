"""Collection d'un membre en pages (boutons ◀ ▶) : un résumé par anime, puis ses persos, les plus rares
d'abord. 🔒 (sa propre collection) : verrouiller des persos de la page, qui ne sont plus proposés à la fusion."""
import discord

from services.i18n import t

from .collection_lock import PAGE_SIZE, LockView, page_cards
from .rarity import BY_KEY, RARITIES



def page_count(cards: list[dict]) -> int:
    return max(1, -(-len(cards) // PAGE_SIZE))


def collection_embed(member: discord.Member, cards: list[dict], language: str, page: int = 0) -> discord.Embed:
    embed = discord.Embed(title=t(language, "gacha.collection_title", name=member.display_name), color=0xF5A524)
    embed.set_thumbnail(url=member.display_avatar.url)

    if not cards:
        embed.description = t(language, "gacha.collection_empty")
        return embed

    counts = {rarity.key: 0 for rarity in RARITIES}
    for card in cards:
        counts[card["rarity"]] = counts.get(card["rarity"], 0) + 1

    summary = " · ".join(f"{r.emoji} {r.name(language)} **{counts[r.key]}**" for r in RARITIES)
    lines = [
        f"{BY_KEY[card['rarity']].emoji} **{card['name']}** — {card['anime'] or '?'}" + (" 🔒" if card.get("locked") else "")
        for card in page_cards(cards, page)
    ]
    embed.description = summary + "\n\n" + "\n".join(lines)
    embed.set_footer(text=t(language, "gacha.collection_footer", unique=len(cards))
                     + f" • {page + 1}/{page_count(cards)}")
    return embed


class CollectionView(discord.ui.View):
    """Boutons de pages, utilisables seulement par celui qui a lancé la commande (3 minutes)."""

    def __init__(self, viewer_id: int, member: discord.Member, cards: list[dict], language: str,
                 summary: discord.Embed | None = None):
        super().__init__(timeout=180)
        self.viewer_id, self.member, self.cards, self.language = viewer_id, member, cards, language
        self.summary = summary  # page 0 s'il y en a un
        self.page = 0
        self.message: discord.Message | None = None
        if viewer_id != member.id:  # verrouiller : seulement ses propres persos
            self.remove_item(self.lock)
        self._refresh()

    def _refresh(self) -> None:
        self.previous.disabled = self.page == 0
        self.next.disabled = self.page >= page_count(self.cards) - (0 if self.summary else 1)
        self.lock.disabled = self.card_page() < 0  # le résumé par anime n'a pas de persos à verrouiller

    def card_page(self) -> int:
        """Numéro de la page de persos affichée (-1 : le résumé)."""
        return self.page - (1 if self.summary else 0)

    def embed(self) -> discord.Embed:
        if self.card_page() < 0:
            return self.summary
        return collection_embed(self.member, self.cards, self.language, self.card_page())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.viewer_id

    async def _show(self, interaction: discord.Interaction, step: int) -> None:
        self.page += step
        self._refresh()
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, -1)

    @discord.ui.button(emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, 1)

    @discord.ui.button(emoji="🔒", style=discord.ButtonStyle.secondary)
    async def lock(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        view = LockView(self, page_cards(self.cards, self.card_page()))
        await interaction.response.send_message(view.text(), view=view, ephemeral=True)

    async def on_timeout(self) -> None:
        if self.message is not None:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass
