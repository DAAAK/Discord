import random

import discord
from discord import app_commands

import config

from utils.checks import channel_only


class CoinflipCommands:

    # =====================================================
    # /COINFLIP
    # =====================================================

    @app_commands.command(name="coinflip", description="Lance une pièce.")
    @channel_only(config.GAMES_CHANNEL_ID)
    async def coinflip(self, interaction: discord.Interaction) -> None:

        result = random.choice(
            [
                ("Pile", "🪙"),
                ("Face", "👑"),
            ]
        )

        name, emoji = result

        embed = discord.Embed(
            title="🪙 Coin Flip",
            description=(
                f"{interaction.user.mention} lance la pièce...\n\n"
                f"{emoji} **{name} !**"
            ),
            color=discord.Color.gold(),
        )

        await interaction.response.send_message(embed=embed)
