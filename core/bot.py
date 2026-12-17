import discord
from discord.ext import commands

import config
from core.extensions import load_extensions, sync_guild_commands
from core.intents import build_intents
from core.members import initialize_guild_users, register_new_member
from database import Database
from events.messages import MessageEvents
from services.twitch import TwitchService
from services.xp import XPService


class DiscordBot(commands.Bot):

    def __init__(self):
        super().__init__(command_prefix="!", intents=build_intents())

        self.database = Database(config.DATABASE_URL)
        self.xp_service = XPService(
            database=self.database,
            guild_id=config.GUILD_ID,
            level_channel_id=config.LEVEL_CHANNEL_ID,
        )

        self.twitch_service = TwitchService(
            client_id=config.TWITCH_CLIENT_ID,
            client_secret=config.TWITCH_CLIENT_SECRET,
        )

        self.message_events = MessageEvents(self.xp_service)

    async def setup_hook(self):
        print("Initialisation du bot...")

        await self.database.connect()

        if await self.database.test_connection():
            print("✅ Test PostgreSQL réussi.")

        await load_extensions(self)
        await sync_guild_commands(self)

    async def on_message(self, message: discord.Message) -> None:
        await self.message_events.on_message(message)

        await self.process_commands(message)

    async def initialize_guild_users(self) -> None:
        await initialize_guild_users(self, self.database)

    async def on_member_join(self, member: discord.Member):
        await register_new_member(self.database, member)

    async def close(self):
        await self.database.disconnect()
        await super().close()

    async def on_ready(self):
        if self.user is None:
            return

        await self.initialize_guild_users()
