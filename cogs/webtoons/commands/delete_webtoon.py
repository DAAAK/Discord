import discord
from discord import app_commands

import config

from cogs.webtoons.autocomplete import WebtoonAutocompleteMixin
from utils.checks import has_required_role, channel_only


class DeleteWebtoonMixin:

    # =====================================================
    # /DELETE-WEBTOON
    # =====================================================

    @app_commands.command(name="delete-webtoon", description="Supprime un webtoon.")
    @app_commands.describe(name="Webtoon à supprimer")
    @app_commands.autocomplete(name=WebtoonAutocompleteMixin.webtoon_autocomplete)
    @has_required_role()
    @channel_only(config.WEBTOON_CHANNEL_ID)
    async def delete_webtoon(self, interaction: discord.Interaction, name: str) -> None:

        deleted = await self.database.delete_webtoon(name)

        if not deleted:
            await interaction.response.send_message(
                f"❌ `{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_webtoon_message()

        await interaction.response.send_message(
            f"🗑️ **{name}** supprimé.", ephemeral=True
        )
