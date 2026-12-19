import random

import discord
from discord import app_commands

from cogs.games.rps.views.replay import RPSReplayView


class RPSVsBot:

    async def rps_vs_bot(
        self,
        interaction: discord.Interaction,
        choice: app_commands.Choice[str],
    ) -> None:

        bot_choice = random.choice(
            [
                "rock",
                "paper",
                "scissors",
            ]
        )

        emojis = {
            "rock": "🪨",
            "paper": "📄",
            "scissors": "✂️",
        }

        names = {
            "rock": "Pierre",
            "paper": "Papier",
            "scissors": "Ciseaux",
        }

        user_choice = choice.value

        if user_choice == bot_choice:

            result = "🤝 **Égalité !**"
            color = discord.Color.orange()

        elif (
            (user_choice == "rock" and bot_choice == "scissors")
            or (user_choice == "paper" and bot_choice == "rock")
            or (user_choice == "scissors" and bot_choice == "paper")
        ):

            result = f"🏆 {interaction.user.mention} " f"**a gagné !**"

            color = discord.Color.green()

        else:

            result = "🤖 **Le bot a gagné !**"
            color = discord.Color.red()

        embed = discord.Embed(
            title="⚔️ Pierre • Papier • Ciseaux",
            description=(f"{interaction.user.mention} " f"VS 🤖 **K.R.O.T.E**"),
            color=color,
        )

        embed.add_field(
            name=interaction.user.display_name,
            value=(f"{emojis[user_choice]} " f"**{names[user_choice]}**"),
            inline=True,
        )

        embed.add_field(
            name="K.R.O.T.E",
            value=(f"{emojis[bot_choice]} " f"**{names[bot_choice]}**"),
            inline=True,
        )

        embed.add_field(
            name="Résultat",
            value=result,
            inline=False,
        )

        view = RPSReplayView(self, await self.bot.guild_settings.language(interaction.guild_id))
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
