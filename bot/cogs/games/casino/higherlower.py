import discord
from discord import app_commands

from services.economy import place_bet
from utils.checks import channel_only

from .higherlower_view import HigherLowerView


class HigherLowerCommand:

    @app_commands.command(name="higherlower", description="Plus ou moins : devine si la carte suivante est plus haute.")
    @app_commands.describe(mise="Pièces misées : chaque bonne réponse augmente le gain, encaisse quand tu veux")
    @channel_only("games")
    async def higherlower(self, interaction: discord.Interaction,
                          mise: app_commands.Range[int, 1, 1_000_000_000]) -> None:
        options = await place_bet(self.bot, interaction, mise)
        if options is None:
            return

        language = await self.bot.guild_settings.language(interaction.guild_id)
        view = HigherLowerView(self, interaction, mise, options, language)
        await interaction.response.send_message(embed=view.embed(), view=view, files=view.files())
        view.message = await interaction.original_response()
