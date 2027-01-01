import asyncio

from discord.ext import commands

from .anime_top import GachaAnimeTopCommand
from .best_command import GachaBestCommand
from .card import GachaCardCommand
from .claim import ClaimButton
from .claim_roll import GachaClaimMixin
from .collection import GachaCollectionCommand
from .draw import GachaDrawMixin
from .fusion import GachaFusionCommand
from .market import GachaMarketCommands
from .market_core import BuyButton
from .paid import GachaPremiumCommand
from .ranking import fill_ranking
from .reset import GachaResetCommand
from .reset_timers import GachaResetTimersCommand
from .roll import GachaRollCommand
from .search import GachaSearchCommand
from .timers import GachaTimersCommand
from .top import GachaTopCommand
from .trade import GachaTradeCommand
from .trio import fill_animes


class GachaCog(GachaRollCommand, GachaCollectionCommand, GachaCardCommand, GachaTradeCommand, GachaFusionCommand,
               GachaPremiumCommand, GachaMarketCommands, GachaTopCommand, GachaBestCommand, GachaSearchCommand,
               GachaResetCommand, GachaResetTimersCommand, GachaTimersCommand, GachaAnimeTopCommand, GachaClaimMixin, GachaDrawMixin,
               commands.Cog):
    """Gacha exclusif de persos d'anime (un perso = un seul propriétaire par serveur) : un tirage par heure
    (réglable sur le site) à claim avant les autres, XP selon la rareté, collections, échanges entre membres
    (avec des pièces en plus), fusion de 5 persos, tirages payés."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.filler: asyncio.Task | None = None
        self.ranking: asyncio.Task | None = None

    async def cog_load(self) -> None:
        # boutons Claim et Acheter sans limite de temps, même après un redémarrage
        self.bot.add_dynamic_items(ClaimButton, BuyButton)
        self.filler = asyncio.create_task(fill_animes(self.bot))  # affiches et trios des animes (AniList)
        self.ranking = asyncio.create_task(fill_ranking(self.bot))  # classement des cartes (/chercher-carte)

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(ClaimButton, BuyButton)
        for task in (self.filler, self.ranking):
            if task is not None:
                task.cancel()
