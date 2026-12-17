import random

import discord
from discord import app_commands

import config

from utils.checks import channel_only


class DiceCommands:

    # =====================================================
    # /DICE
    # =====================================================

    @app_commands.command(name="dice", description="Lance un dé.")
    @app_commands.describe(sides="Nombre de faces du dé")
    @channel_only(config.GAMES_CHANNEL_ID)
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

        await interaction.response.send_message(embed=embed)
