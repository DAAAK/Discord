"""🔒 sous /collection : menu privé pour verrouiller des persos de la page affichée. Un perso verrouillé n'est
plus proposé à la fusion ; un échange ou une vente le déverrouille (le nouveau propriétaire choisit)."""
import discord

from services.i18n import t

PAGE_SIZE = 15  # persos par page de /collection (un menu Discord en accepte 25)


def page_cards(cards: list[dict], page: int) -> list[dict]:
    return cards[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]


class LockView(discord.ui.View):

    def __init__(self, collection, cards: list[dict], saved: bool = False):
        super().__init__(timeout=180)
        self.collection, self.cards, self.saved = collection, cards, saved
        options = [discord.SelectOption(label=card["name"][:100], value=str(card["characterid"]), emoji="🔒",
                                        description=(card["anime"] or "?")[:100], default=bool(card.get("locked")))
                   for card in cards]
        menu = discord.ui.Select(placeholder=t(collection.language, "gacha.lock_placeholder"), options=options,
                                 min_values=0, max_values=len(options))
        menu.callback = self._select
        self.add_item(menu)

    def text(self) -> str:
        language = self.collection.language
        if not self.saved:
            return t(language, "gacha.lock_intro")
        return t(language, "gacha.lock_saved", count=sum(1 for card in self.cards if card.get("locked")))

    async def _select(self, interaction: discord.Interaction) -> None:
        locked = {int(value) for value in interaction.data.get("values", [])}
        member = self.collection.member
        await interaction.client.database.set_gacha_locks(
            member.guild.id, member.id, [card["characterid"] for card in self.cards], list(locked))
        for card in self.cards:  # les mêmes fiches que la collection affichée : 🔒 à jour au prochain affichage
            card["locked"] = card["characterid"] in locked
        view = LockView(self.collection, self.cards, saved=True)
        await interaction.response.edit_message(content=view.text(), view=view)
        message = self.collection.message
        if message is not None and self.collection.card_page() >= 0:
            try:
                await message.edit(embed=self.collection.embed(), view=self.collection)
            except discord.HTTPException:
                pass
