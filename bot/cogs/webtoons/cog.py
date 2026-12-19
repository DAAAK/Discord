import discord
from discord.ext import commands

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

    async def cog_load(self) -> None:
        # Rebranche les boutons ◀ ▶ sur le message Webtoons de chaque serveur.
        for guild_id, _channel_id, message_id in await self.database.get_all_guild_messages("webtoons"):
            webtoons = await self.database.get_all_webtoons(guild_id)

            if webtoons:
                self.bot.add_view(WebtoonView(webtoons=webtoons), message_id=message_id)

    @commands.Cog.listener()
    async def on_guild_configured(self, guild: discord.Guild) -> None:
        if await self.bot.guild_settings.is_enabled(guild.id, "webtoons"):
            await self.refresh_webtoon_message(guild.id)
