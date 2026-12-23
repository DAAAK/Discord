"""Plus ou moins : la carte suivante est-elle plus haute ou plus basse ? Chaque bonne réponse multiplie
le gain (d'autant plus que c'était risqué) ; une erreur fait tout perdre ; on encaisse quand on veut.
Les cartes sont dessinées (services/images/playing_cards.py) : les dernières tirées, celle en jeu entourée d'or."""
from functools import partial

import discord

from services.economy import coins
from services.i18n import t
from services.images.playing_cards import card_row

from .base import CasinoView
from .cards import draw, show

IMAGE = "higherlower.png"
SHOWN = 7  # cartes affichées : les dernières tirées

def odds(rank: int, higher: bool, edge: int = 5) -> float | None:
    """Multiplicateur d'une bonne réponse depuis la carte `rank` (As 1 à Roi 13), None si impossible.
    Une carte de même rang est retirée : il reste 12 rangs possibles. Le bot garde `edge` % à chaque carte
    (higherLowerEdge, réglable sur le site ; à 0, le jeu ne rapporte ni ne coûte rien sur la durée)."""
    wins = 13 - rank if higher else rank - 1
    return (100 - edge) / 100 * 12 / wins if wins else None


class HigherLowerView(CasinoView):

    def __init__(self, cog, interaction: discord.Interaction, bet: int, options: dict, language: str):
        super().__init__(cog, interaction, bet, options, language)
        self.cards, self.multiplier = [draw()], 1.0
        self.refresh()

    @property
    def gain(self) -> int:
        return int(self.bet * self.multiplier)

    def refresh(self) -> None:
        self.clear_items()
        rank = self.cards[-1][0]
        for higher, key, emoji in ((True, "games.hl_higher", "⬆️"), (False, "games.hl_lower", "⬇️")):
            factor = odds(rank, higher, self.options["higherLowerEdge"])
            label = t(self.language, key) + (f" ×{factor:.2f}" if factor else "")
            self.button(label, discord.ButtonStyle.primary, partial(self.guess, higher), emoji, disabled=not factor)
        self.button(t(self.language, "games.hl_cashout", amount=coins(self.gain, self.options)),
                    discord.ButtonStyle.success, self.cash_out, "💰", disabled=len(self.cards) == 1)

    def embed(self, result: str | None = None) -> discord.Embed:
        lines = [t(self.language, "games.hl_gain", amount=coins(self.gain, self.options),
                   multiplier=f"{self.multiplier:.2f}")]
        if result:
            lines.append(f"\n{result}")
        embed = discord.Embed(title=t(self.language, "games.hl_title"), description="\n".join(lines), color=0xE67E22)
        embed.set_footer(text=t(self.language, "games.hl_rules"))
        embed.set_image(url=f"attachment://{IMAGE}")
        return embed

    def files(self) -> list[discord.File]:
        label = t(self.language, "games.hl_card", card=show(self.cards[-1]).strip("`"))
        return [discord.File(card_row(self.cards[-SHOWN:], label), filename=IMAGE)]

    async def guess(self, higher: bool, interaction: discord.Interaction) -> None:
        rank = self.cards[-1][0]
        card = draw()
        while card[0] == rank:  # même rang : on retire (ni gagné ni perdu)
            card = draw()
        self.cards.append(card)

        if (card[0] > rank) != higher:
            self.multiplier = 0
            await self.close(interaction, 0, self.cog.higherlower, t(self.language, "games.hl_wrong"))
            return
        self.multiplier *= odds(rank, higher, self.options["higherLowerEdge"])
        self.refresh()
        await self.show(interaction, self.embed(), self)

    async def cash_out(self, interaction: discord.Interaction) -> None:
        await self.close(interaction, self.gain, self.cog.higherlower,
                         t(self.language, "games.hl_cashed", count=len(self.cards) - 1))

    async def on_timeout(self) -> None:  # sans réponse : on encaisse pour lui (ou mise rendue s'il n'a pas joué)
        await self.cash_out(None)
