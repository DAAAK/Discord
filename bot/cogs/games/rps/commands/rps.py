import discord
from discord import app_commands

from utils.checks import channel_only


class RPSCommands:

    # =====================================================
    # /RPS
    # =====================================================

    @app_commands.command(name="rps", description="Joue à Pierre-Papier-Ciseaux.")
    @app_commands.describe(
        choice="Ton choix",
        user="Utilisateur à défier (vide = jouer contre le bot)",
        mise="Pièces misées : le gagnant remporte la mise",
    )
    @app_commands.choices(
        choice=[
            app_commands.Choice(
                name="🪨 Pierre",
                value="rock",
            ),
            app_commands.Choice(
                name="📄 Papier",
                value="paper",
            ),
            app_commands.Choice(
                name="✂️ Ciseaux",
                value="scissors",
            ),
        ]
    )
    @channel_only("games")
    async def rps(
        self,
        interaction: discord.Interaction,
        choice: app_commands.Choice[str],
        user: discord.Member | None = None,
        mise: app_commands.Range[int, 1, 1_000_000_000] | None = None,
    ) -> None:

        # =====================================================
        # VS BOT
        # =====================================================

        if user is None:

            await self.rps_vs_bot(interaction, choice, mise)

            return

        # =====================================================
        # VS USER
        # =====================================================

        await self.rps_vs_user(interaction, choice, user, mise)
