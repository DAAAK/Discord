import discord


class QueueButton:

    # =====================================================
    # QUEUE
    # =====================================================

    @discord.ui.button(
        label="Queue",
        emoji="📜",
        style=discord.ButtonStyle.secondary,
        custom_id="music:queue",
    )
    async def queue(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        state = self.cog.get_state(self.guild_id)

        if not state.queue:

            await interaction.response.send_message(
                "📭 La file d'attente est vide.",
                ephemeral=True,
            )
            return

        lines = []

        for index, track in enumerate(
            state.queue[:10],
            start=1,
        ):

            lines.append(
                f"`{index}.` "
                f"**{track.title}** "
                f"`{self.cog.format_duration(track.duration)}`"
            )

        if len(state.queue) > 10:

            lines.append(f"\n… et " f"{len(state.queue) - 10} " f"autre(s).")

        embed = discord.Embed(
            title="🎶 File d'attente",
            description="\n".join(lines),
            color=discord.Color.blurple(),
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True,
        )
