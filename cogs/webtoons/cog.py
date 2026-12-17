from discord.ext import commands

import config

from cogs.webtoons.autocomplete import WebtoonAutocompleteMixin
from cogs.webtoons.commands import WebtoonCommandsMixin
from cogs.webtoons.constants import STATUSES
from cogs.webtoons.errors import WebtoonErrorsMixin
from cogs.webtoons.message import WebtoonMessageMixin
from cogs.webtoons.views import WebtoonView
from database import Database


class WebtoonsCog(
    WebtoonMessageMixin,
    WebtoonAutocompleteMixin,
    WebtoonCommandsMixin,
    WebtoonErrorsMixin,
    commands.Cog,
):

    STATUSES = STATUSES

    def __init__(self, bot: commands.Bot, database: Database):
        self.bot = bot
        self.database = database

        self.webtoon_view = None

    async def cog_load(self) -> None:

        webtoons = await self.database.get_all_webtoons()

        if not webtoons:
            return

        self.webtoon_view = WebtoonView(webtoons=webtoons)

        self.bot.add_view(self.webtoon_view, message_id=config.WEBTOON_MESSAGE_ID)

        print("📚 Vue Webtoons persistante enregistrée.")
