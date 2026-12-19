import discord
from discord import app_commands

from services.i18n import t

from cogs.games.replay import REPLAY_SECONDS

CHOICES = [("rock", "Pierre", "🪨"), ("paper", "Papier", "📄"), ("scissors", "Ciseaux", "✂️")]


class RPSReplayView(discord.ui.View):
    """Rejouer à Pierre-Papier-Ciseaux : on choisit directement son coup avec un bouton.
    Contre le bot : n'importe qui rejoue. En duel : un des deux joueurs relance une revanche.
    La revanche reprend la même mise."""

    def __init__(self, cog, language: str, players: tuple[discord.Member, discord.Member] | None = None,
                 bet: int | None = None):
        super().__init__(timeout=REPLAY_SECONDS)
        self.cog, self.language, self.players, self.bet = cog, language, players, bet
        self.message: discord.Message | None = None
        self.used = False

        for value, name, emoji in CHOICES:
            button = discord.ui.Button(label=name, emoji=emoji, style=discord.ButtonStyle.secondary)
            button.callback = self._make_callback(app_commands.Choice(name=f"{emoji} {name}", value=value))
            self.add_item(button)

    def _make_callback(self, choice: app_commands.Choice[str]):
        async def callback(interaction: discord.Interaction) -> None:
            await self._replay(interaction, choice)
        return callback

    async def _replay(self, interaction: discord.Interaction, choice: app_commands.Choice[str]) -> None:
        if self.players and interaction.user.id not in {player.id for player in self.players}:
            await interaction.response.send_message(t(self.language, "games.rematch_players_only"), ephemeral=True)
            return
        if self.used:
            await interaction.response.send_message(t(self.language, "games.replay_used"), ephemeral=True)
            return

        self.used = True
        self.stop()
        try:
            await interaction.message.edit(view=None)
        except discord.HTTPException:
            pass

        if self.players is None:
            await self.cog.rps_vs_bot(interaction, choice, self.bet)
            return

        opponent = next(player for player in self.players if player.id != interaction.user.id)
        await self.cog.rps_vs_user(interaction, choice, opponent, self.bet)

    async def on_timeout(self) -> None:
        if self.message is not None and not self.used:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass
