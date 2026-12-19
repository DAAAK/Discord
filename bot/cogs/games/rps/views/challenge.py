import discord

from cogs.games.rps.views.lifecycle import RPSLifecycleMixin
from cogs.games.rps.views.play import RPSPlayMixin
from cogs.games.rps.views.stakes import RPSStakesMixin
from cogs.games.rps.views.utils import RPSUtilsMixin


class RPSChallengeView(
    RPSUtilsMixin,
    RPSStakesMixin,
    RPSPlayMixin,
    RPSLifecycleMixin,
    discord.ui.View,
):

    def __init__(
        self,
        cog,
        challenger: discord.Member,
        opponent: discord.Member,
        challenger_choice: str,
        bet: int | None = None,
        options: dict | None = None,
    ):
        super().__init__(timeout=60)

        self.cog = cog
        self.challenger = challenger
        self.opponent = opponent
        self.challenger_choice = challenger_choice
        self.bet, self.options = bet, options  # mise de chacun, réglages de l'économie

        self.message: discord.Message | None = None
        self.finished = False

    # =====================================================
    # BUTTONS
    # =====================================================

    @discord.ui.button(
        label="Pierre",
        emoji="🪨",
        style=discord.ButtonStyle.secondary,
    )
    async def rock(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        await self.play(
            interaction,
            "rock",
        )

    @discord.ui.button(
        label="Papier",
        emoji="📄",
        style=discord.ButtonStyle.primary,
    )
    async def paper(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        await self.play(
            interaction,
            "paper",
        )

    @discord.ui.button(
        label="Ciseaux",
        emoji="✂️",
        style=discord.ButtonStyle.danger,
    )
    async def scissors(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        await self.play(
            interaction,
            "scissors",
        )
