from discord.ext import commands

from .card import GachaCardCommand
from .collection import GachaCollectionCommand
from .draw import GachaDrawMixin
from .fusion import GachaFusionCommand
from .paid import GachaPremiumCommand
from .roll import GachaRollCommand
from .trade import GachaTradeCommand


class GachaCog(GachaRollCommand, GachaCollectionCommand, GachaCardCommand, GachaTradeCommand, GachaFusionCommand,
               GachaPremiumCommand, GachaDrawMixin, commands.Cog):
    """Gacha de persos d'anime : un tirage par heure (réglable sur le site), XP selon la rareté,
    collections, échanges entre membres (avec des pièces en plus), fusion des doublons, tirages payés."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
