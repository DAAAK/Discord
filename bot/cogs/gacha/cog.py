from discord.ext import commands

from .card import GachaCardCommand
from .collection import GachaCollectionCommand
from .fusion import GachaFusionCommand
from .quiz import GachaQuizCommand
from .roll import GachaRollCommand
from .trade import GachaTradeCommand


class GachaCog(GachaRollCommand, GachaCollectionCommand, GachaCardCommand, GachaTradeCommand, GachaFusionCommand,
               GachaQuizCommand, commands.Cog):
    """Gacha de persos d'anime : un tirage par heure (réglable sur le site), XP selon la rareté,
    collections, échanges entre membres, fusion des doublons, quiz perso."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.quiz_channels: set[int] = set()  # un seul quiz à la fois par salon
