import random

import discord
from discord import app_commands

from utils.checks import channel_only

from cogs.games.replay import ReplayView


class DiceCommands:

    # =====================================================
    # /DICE
    # =====================================================

    @app_commands.command(name="dice", description="Lance un dé.")
    @app_commands.describe(sides="Nombre de faces du dé")
    @channel_only("games")
    async def dice(
        self,
        interaction: discord.Interaction,
        sides: app_commands.Range[int, 2, 100] = 6,
    ) -> None:

        result = random.randint(1, sides)

        embed = discord.Embed(
            title="🎲 Dice",
            description=(
                f"{interaction.user.mention} lance un "
                f"**D{sides}**...\n\n"
                f"🎯 Résultat : **{result}**"
            ),
            color=discord.Color.blue(),
        )

        view = await ReplayView.create(self, self.dice, interaction.guild_id, sides=sides)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
