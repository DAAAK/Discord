import discord

from services.guild_settings import GuildSettingsService
from services.xp import XPService


class MessageEvents:
    def __init__(self, xp_service: XPService, guild_settings: GuildSettingsService):
        self.xp_service = xp_service
        self.guild_settings = guild_settings

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return

        if not await self.guild_settings.is_enabled(message.guild.id, "xp"):
            return

        await self.xp_service.process_message(message)
