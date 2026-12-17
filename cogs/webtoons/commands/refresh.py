import discord
from discord import app_commands

import config

from utils.checks import has_required_role, channel_only


class RefreshWebtoonsMixin:

    # =====================================================
    # /WEBTOONS
    # =====================================================

    @app_commands.command(name="webtoons", description="Actualise le message Webtoons.")
    @has_required_role()
    @channel_only(config.WEBTOON_CHANNEL_ID)
    async def webtoons(self, interaction: discord.Interaction) -> None:

        await interaction.response.defer(ephemeral=True)

        await self.refresh_webtoon_message()

        await interaction.followup.send(
            "✅ Le message Webtoons a été actualisé.", ephemeral=True
        )
