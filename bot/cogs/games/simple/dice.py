import random

import discord
from discord import app_commands

from services.bets import settle_bet
from services.economy import place_bet
from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView


class DiceCommands:

    # =====================================================
    # /DICE
    # =====================================================

    @app_commands.command(name="dice", description="Lance un dé.")
    @app_commands.describe(sides="Nombre de faces du dé",
                           mise="Pièces misées : le bot lance aussi, le plus haut gagne (mise doublée)")
    @channel_only("games")
    async def dice(
        self,
        interaction: discord.Interaction,
        sides: app_commands.Range[int, 2, 100] = 6,
        mise: app_commands.Range[int, 1, 1_000_000_000] | None = None,
    ) -> None:
        options = mise and await place_bet(self.bot, interaction, mise)
        if mise and options is None:
            return

        result = random.randint(1, sides)
        description = f"{interaction.user.mention} lance un **D{sides}**...\n\n🎯 Résultat : **{result}**"

        if mise:  # duel contre le bot : le plus haut gagne, égalité = mise rendue
            language = await self.bot.guild_settings.language(interaction.guild_id)
            bot_result = random.randint(1, sides)
            outcome = "win" if result > bot_result else "draw" if result == bot_result else "lose"
            description += "\n" + t(language, "games.dice_bot", result=bot_result)
            description += "\n" + await settle_bet(self.bot, interaction.guild_id, interaction.user.id, mise, outcome,
                                                   options, language, channel=getattr(interaction, "channel", None))

        embed = discord.Embed(title="🎲 Dice", description=description, color=discord.Color.blue())
        view = await ReplayView.create(self, self.dice, interaction.guild_id, sides=sides, mise=mise)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
