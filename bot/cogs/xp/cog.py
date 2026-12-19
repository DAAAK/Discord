from discord.ext import commands

from database import Database
from services.images import ImageService

from .slash import (
    AdminXPCommandsMixin, LeaderboardCommandMixin, ProfileCommandMixin, RankCommandMixin, ResetXPCommandMixin,
)


class XPCog(
    LeaderboardCommandMixin, AdminXPCommandsMixin, ResetXPCommandMixin, RankCommandMixin, ProfileCommandMixin,
    commands.Cog,
):

    def __init__(self, bot: commands.Bot, database: Database):
        self.bot = bot
        self.database = database

        self.image_service = ImageService()
