import discord
from discord import app_commands

from cogs.webtoons.autocomplete import WebtoonAutocompleteMixin
from utils.checks import requires_permissions, channel_only


class DeleteWebtoonMixin:

    # =====================================================
    # /DELETE-WEBTOON
    # =====================================================

    @app_commands.command(name="delete-webtoon", description="Supprime un webtoon.")
    @app_commands.describe(name="Webtoon à supprimer")
    @app_commands.autocomplete(name=WebtoonAutocompleteMixin.webtoon_autocomplete)
    @requires_permissions(manage_guild=True)
    @channel_only("webtoons")
    async def delete_webtoon(self, interaction: discord.Interaction, name: str) -> None:

        deleted = await self.database.delete_webtoon(interaction.guild_id, name)

        if not deleted:
            await interaction.response.send_message(
                f"❌ `{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_webtoon_message(interaction.guild_id, interaction.channel_id)

        await interaction.response.send_message(
            f"🗑️ **{name}** supprimé.", ephemeral=True
        )
