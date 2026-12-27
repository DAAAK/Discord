import random

import discord
from discord import app_commands

from services.bets import settle_bet
from services.economy import place_bet, reward_game
from services.game_gain import game_gain_line
from services.xp.games import reward_game_xp, xp_text

from cogs.games.rps.views.replay import RPSReplayView
from cogs.games.rps.views.utils import RPSUtilsMixin

OUTCOMES = {"challenger": "win", "draw": "draw", "opponent": "lose"}


class RPSVsBot:

    async def rps_vs_bot(self, interaction: discord.Interaction, choice: app_commands.Choice[str],
                         bet: int | None = None) -> None:
        options = bet and await place_bet(self.bot, interaction, bet)
        if bet and options is None:
            return

        language = await self.bot.guild_settings.language(interaction.guild_id)
        user_choice, bot_choice = choice.value, random.choice(["rock", "paper", "scissors"])
        winner = RPSUtilsMixin.get_winner(user_choice, bot_choice)

        if winner == "draw":
            result, color = "🤝 **Égalité !**", discord.Color.orange()
        elif winner == "challenger":
            result, color = f"🏆 {interaction.user.mention} **a gagné !**", discord.Color.green()
        else:
            result, color = "🤖 **Le bot a gagné !**", discord.Color.red()

        if winner == "challenger":
            xp = await reward_game_xp(self.bot, interaction.user, "rpsXp", interaction.channel)
            result += ("\n" + xp_text(language, xp)) if xp else ""
        if bet:
            result += "\n" + await settle_bet(self.bot, interaction.guild_id, interaction.user.id, bet,
                                              OUTCOMES[winner], options, language, power="rps",
                                              channel=getattr(interaction, "channel", None))
        elif winner == "challenger":
            gained, economy = await reward_game(self.bot, interaction.user, "rpsWin")
            won = await game_gain_line(self.bot, interaction.user, language, gained, economy, "rpsWin")
            result += ("\n" + won) if won else ""

        embed = discord.Embed(title="⚔️ Pierre • Papier • Ciseaux",
                              description=f"{interaction.user.mention} VS 🤖 **K.R.O.T.E**", color=color)
        for name, played in ((interaction.user.display_name, user_choice), ("K.R.O.T.E", bot_choice)):
            embed.add_field(name=name, value=f"{RPSUtilsMixin.get_emoji(played)} **{RPSUtilsMixin.get_name(played)}**")
        embed.add_field(name="Résultat", value=result, inline=False)

        view = RPSReplayView(self, language, bet=bet)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
