import random

import discord
from discord import app_commands

from services.bets import settle_bet
from services.economy import place_bet
from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

SIDES = {"pile": ("Pile", "🪙"), "face": ("Face", "👑")}


class CoinflipCommands:

    # =====================================================
    # /COINFLIP
    # =====================================================

    @app_commands.command(name="coinflip", description="Lance une pièce.")
    @app_commands.describe(choix="Pile ou face (pour parier)", mise="Pièces misées : doublées si tu as bon")
    @app_commands.choices(choix=[
        app_commands.Choice(name="🪙 Pile", value="pile"),
        app_commands.Choice(name="👑 Face", value="face"),
    ])
    @channel_only("games")
    async def coinflip(self, interaction: discord.Interaction, choix: app_commands.Choice[str] | None = None,
                       mise: app_commands.Range[int, 1, 1_000_000_000] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)

        if mise and choix is None:
            await interaction.response.send_message(t(language, "economy.bet_needs_side"), ephemeral=True)
            return
        options = mise and await place_bet(self.bot, interaction, mise)
        if mise and options is None:
            return

        side = random.choice(list(SIDES))
        name, emoji = SIDES[side]
        description = f"{interaction.user.mention} lance la pièce...\n\n{emoji} **{name} !**"

        if choix is not None:
            won = side == choix.value
            description += "\n" + t(language, "games.guess_right" if won else "games.guess_wrong")
        if mise:
            outcome = "win" if won else "lose"
            description += "\n" + await settle_bet(self.bot, interaction.guild_id, interaction.user.id, mise, outcome,
                                                   options, language, channel=getattr(interaction, "channel", None))

        embed = discord.Embed(title="🪙 Coin Flip", description=description, color=discord.Color.gold())
        view = await ReplayView.create(self, self.coinflip, interaction.guild_id, choix=choix, mise=mise)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
