from discord.ext import commands

from cogs.twitch.autocomplete import TwitchAutocompleteMixin
from cogs.twitch.commands import TwitchCommandsMixin
from cogs.twitch.errors import TwitchErrorsMixin
from cogs.twitch.notifications import TwitchNotificationsMixin
from cogs.twitch.tasks import TwitchTasksMixin
from database import Database
from services.twitch import TwitchService


class TwitchCog(
    TwitchAutocompleteMixin,
    TwitchCommandsMixin,
    TwitchTasksMixin,
    TwitchNotificationsMixin,
    TwitchErrorsMixin,
    commands.Cog,
):

    def __init__(
        self,
        bot: commands.Bot,
        database: Database,
        twitch_service: TwitchService,
    ):
        self.bot = bot
        self.database = database
        self.twitch_service = twitch_service

        self.check_streamers.start()

    # =====================================================
    # CLOSE
    # =====================================================

    def cog_unload(self) -> None:
        self.check_streamers.cancel()
