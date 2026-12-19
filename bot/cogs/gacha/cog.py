from discord.ext import commands

from .collection import GachaCollectionCommand
from .roll import GachaRollCommand


class GachaCog(GachaRollCommand, GachaCollectionCommand, commands.Cog):
    """Gacha de persos d'anime : un tirage par heure (réglable sur le site), XP selon la rareté."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
