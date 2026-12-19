from discord.ext import commands

from database import Database

from .autocomplete import GifAutocompleteMixin
from .slash import SendGifMixin, AddGifMixin, EditGifMixin


class GifsCog(
    EditGifMixin, AddGifMixin, SendGifMixin, GifAutocompleteMixin, commands.Cog
):

    def __init__(self, bot: commands.Bot, database: Database):
        self.bot = bot
        self.database = database
