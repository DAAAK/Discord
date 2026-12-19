import discord
from discord import app_commands

from database import Database


class GifAutocompleteMixin:

    database: Database

    # =====================================================
    # AUTOCOMPLETE
    # =====================================================

    async def gif_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:

        gifs = await self.database.get_gifs(interaction.guild_id)

        current = current.lower()

        return [
            app_commands.Choice(name=name, value=name)
            for name, _ in gifs
            if current in name.lower()
        ][:25]
