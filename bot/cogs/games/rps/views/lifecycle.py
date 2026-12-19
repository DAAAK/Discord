import discord


class RPSLifecycleMixin:

    # =====================================================
    # INTERACTION CHECK
    # =====================================================

    async def interaction_check(
        self,
        interaction: discord.Interaction,
    ) -> bool:

        if interaction.user.id != self.opponent.id:

            await interaction.response.send_message(
                "❌ Ce duel ne t'est pas destiné.",
                ephemeral=True,
            )

            return False

        return True

    # =====================================================
    # TIMEOUT
    # =====================================================

    async def on_timeout(self) -> None:

        if self.finished:
            return

        self.finished = True
        await self.refund_challenger()

        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True

        if self.message is None:
            return

        embed = discord.Embed(
            title="⌛ Duel expiré",
            description=(
                f"{self.opponent.mention} n'a pas répondu "
                f"au défi de {self.challenger.mention}."
            ),
            color=discord.Color.dark_grey(),
        )

        try:
            await self.message.edit(
                embed=embed,
                view=self,
            )
        except discord.HTTPException:
            pass
