import discord
from discord import app_commands
from discord.ext import commands

from database import Database
from services.permissions import module_for_cog
from utils.permanent_message import upsert_permanent_message


class HelpMessageMixin:

    bot: commands.Bot
    database: Database

    # =====================================================
    # AUTOCOMPLETE COMMAND
    # =====================================================

    async def command_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:

        commands_list = await self.database.get_all_commands(interaction.guild_id)

        current = current.lower()

        return [
            app_commands.Choice(name=name, value=name)
            for name, _ in commands_list
            if current in name.lower()
        ][:25]

    async def _default_commands(self, guild_id: int) -> list[tuple[str, str]]:
        """Sans entrée personnalisée : les commandes des modules activés."""
        result = []

        for command in self.bot.tree.get_commands():
            if command.default_permissions is not None or not command.binding:
                continue  # commandes réservées au staff : pas dans le menu public

            module = module_for_cog(type(command.binding).__name__)

            if module and not await self.bot.guild_settings.is_enabled(guild_id, module.key):
                continue

            result.append((command.name, command.description))

        return result

    async def refresh_help_message(
        self, guild_id: int, fallback_channel_id: int | None = None
    ) -> bool:

        commands_list = await self.database.get_all_commands(guild_id)
        commands_list = commands_list or await self._default_commands(guild_id)
        commands_list.sort(key=lambda item: item[0].lower())

        embed = discord.Embed(
            title="📖 Here are the commands you can use", color=discord.Color.green()
        )

        if not commands_list:
            embed.description = "*No commands registered.*"

        for name, description in commands_list[:25]:
            command_name = name if name.startswith("/") else f"/{name}"
            embed.add_field(name=command_name, value=description, inline=True)

        message = await upsert_permanent_message(
            self.bot, guild_id, "help", embed, fallback_channel_id=fallback_channel_id
        )

        return message is not None
