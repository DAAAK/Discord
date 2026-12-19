from discord.ext import commands

from database import Database
from services.images import ImageService

from .slash import RankCommandMixin, AdminXPCommandsMixin, LeaderboardCommandMixin, ProfileCommandMixin


class XPCog(
    LeaderboardCommandMixin, AdminXPCommandsMixin, RankCommandMixin, ProfileCommandMixin, commands.Cog
):

    def __init__(self, bot: commands.Bot, database: Database):
        self.bot = bot
        self.database = database

        self.image_service = ImageService()
