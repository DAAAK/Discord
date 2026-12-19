import discord
from discord import app_commands

from utils.checks import requires_permissions, channel_only


class RefreshWebtoonsMixin:

    # =====================================================
    # /WEBTOONS
    # =====================================================

    @app_commands.command(name="webtoons", description="Actualise le message Webtoons.")
    @requires_permissions(manage_guild=True)
    @channel_only("webtoons")
    async def webtoons(self, interaction: discord.Interaction) -> None:

        await interaction.response.defer(ephemeral=True)

        await self.refresh_webtoon_message(interaction.guild_id, interaction.channel_id)

        await interaction.followup.send(
            "✅ Le message Webtoons a été actualisé.", ephemeral=True
        )
