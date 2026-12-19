import random

import discord
from discord import app_commands

from utils.checks import channel_only

from cogs.games.replay import ReplayView


class CoinflipCommands:

    # =====================================================
    # /COINFLIP
    # =====================================================

    @app_commands.command(name="coinflip", description="Lance une pièce.")
    @channel_only("games")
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

        view = await ReplayView.create(self, self.coinflip, interaction.guild_id)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
