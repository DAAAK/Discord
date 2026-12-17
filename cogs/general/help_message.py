import discord
from discord import app_commands
from discord.ext import commands

import config

from database import Database


class HelpMessageMixin:

    bot: commands.Bot
    database: Database

    # =====================================================
    # AUTOCOMPLETE COMMAND
    # =====================================================

    async def command_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:

        commands_list = await self.database.get_all_commands()

        current = current.lower()

        return [
            app_commands.Choice(name=name, value=name)
            for name, _ in commands_list
            if current in name.lower()
        ][:25]

    async def refresh_help_message(self) -> None:

        channel = self.bot.get_channel(config.COMMANDS_CHANNEL_ID)

        if channel is None:
            try:
                channel = await self.bot.fetch_channel(config.COMMANDS_CHANNEL_ID)
            except discord.HTTPException as error:
                print(f"❌ Impossible de récupérer " f"le salon Commands : {error}")
                return

        try:
            message = await channel.fetch_message(config.COMMANDS_MESSAGE_ID)

        except discord.NotFound:
            print("❌ Le message Help permanent " "n'existe plus.")
            return

        except discord.HTTPException as error:
            print(f"❌ Impossible de récupérer " f"le message Help : {error}")
            return

        commands_list = await self.database.get_all_commands()

        commands_list.sort(key=lambda item: item[0].lower())

        embed = discord.Embed(
            title="📖 Here are the commands you can use", color=discord.Color.green()
        )

        if not commands_list:

            embed.description = "*No commands registered.*"

        else:

            for name, description in commands_list:

                command_name = name if name.startswith("/") else f"/{name}"

                embed.add_field(name=command_name, value=description, inline=True)

        await message.edit(embed=embed)
