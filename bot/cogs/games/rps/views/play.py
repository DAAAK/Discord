import discord

from cogs.games.rps.views.replay import RPSReplayView


class RPSPlayMixin:

    # =====================================================
    # PLAY
    # =====================================================

    async def play(
        self,
        interaction: discord.Interaction,
        opponent_choice: str,
    ) -> None:

        if self.finished:
            await interaction.response.send_message(
                "❌ Ce duel est déjà terminé.",
                ephemeral=True,
            )
            return

        self.finished = True

        winner = self.get_winner(
            self.challenger_choice,
            opponent_choice,
        )

        challenger_display = (
            f"{self.get_emoji(self.challenger_choice)} "
            f"**{self.get_name(self.challenger_choice)}**"
        )

        opponent_display = (
            f"{self.get_emoji(opponent_choice)} "
            f"**{self.get_name(opponent_choice)}**"
        )

        if winner == "draw":

            result = "🤝 **Égalité !**"
            color = discord.Color.orange()

        elif winner == "challenger":

            result = f"🏆 {self.challenger.mention} " f"**remporte le duel !**"

            color = discord.Color.green()

        else:

            result = f"🏆 {self.opponent.mention} " f"**remporte le duel !**"

            color = discord.Color.green()

        embed = discord.Embed(
            title="⚔️ Pierre • Papier • Ciseaux",
            description=(f"{self.challenger.mention} " f"VS {self.opponent.mention}"),
            color=color,
        )

        embed.add_field(
            name=self.challenger.display_name,
            value=challenger_display,
            inline=True,
        )

        embed.add_field(
            name=self.opponent.display_name,
            value=opponent_display,
            inline=True,
        )

        embed.add_field(
            name="Résultat",
            value=result,
            inline=False,
        )

        # Les boutons du duel laissent place à ceux de la revanche
        language = await self.cog.bot.guild_settings.language(interaction.guild_id)
        replay = RPSReplayView(self.cog, language, players=(self.challenger, self.opponent))

        await interaction.response.edit_message(embed=embed, view=replay)
        replay.message = interaction.message

        self.stop()
