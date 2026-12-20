from discord.ext import commands

from .card import GachaCardCommand
from .claim import ClaimButton
from .claim_roll import GachaClaimMixin
from .collection import GachaCollectionCommand
from .draw import GachaDrawMixin
from .fusion import GachaFusionCommand
from .paid import GachaPremiumCommand
from .roll import GachaRollCommand
from .trade import GachaTradeCommand


class GachaCog(GachaRollCommand, GachaCollectionCommand, GachaCardCommand, GachaTradeCommand, GachaFusionCommand,
               GachaPremiumCommand, GachaClaimMixin, GachaDrawMixin, commands.Cog):
    """Gacha exclusif de persos d'anime (un perso = un seul propriétaire par serveur) : un tirage par heure
    (réglable sur le site) à claim avant les autres, XP selon la rareté, collections, échanges entre membres
    (avec des pièces en plus), fusion de 5 persos, tirages payés."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(ClaimButton)  # boutons Claim sans limite de temps, même après un redémarrage

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(ClaimButton)
