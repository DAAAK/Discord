import discord
from discord import app_commands

from ..views import start_setup


class SetupCommandMixin:

    # =====================================================
    # /SETUP
    # =====================================================

    @app_commands.command(
        name="setup", description="Configure le bot : modules et salons de ce serveur."
    )
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.guild_only()
    async def setup(self, interaction: discord.Interaction) -> None:
        await start_setup(interaction)
