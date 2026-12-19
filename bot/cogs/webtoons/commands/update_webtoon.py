import discord
from discord import app_commands

from cogs.webtoons.autocomplete import WebtoonAutocompleteMixin
from utils.checks import requires_permissions, channel_only


class UpdateWebtoonMixin:

    # =====================================================
    # /UPDATE-WEBTOON
    # =====================================================

    @app_commands.command(name="update-webtoon", description="Modifie un webtoon.")
    @app_commands.describe(
        name="Webtoon à modifier", chapter="Nouveau chapitre", status="Nouveau statut"
    )
    @app_commands.autocomplete(
        name=WebtoonAutocompleteMixin.webtoon_autocomplete,
        status=WebtoonAutocompleteMixin.status_autocomplete,
    )
    @requires_permissions(manage_guild=True)
    @channel_only("webtoons")
    async def update_webtoon(
        self,
        interaction: discord.Interaction,
        name: str,
        chapter: app_commands.Range[int, 0, 100000],
        status: str,
    ) -> None:

        if status not in self.STATUSES:
            await interaction.response.send_message(
                "❌ Statut invalide.", ephemeral=True
            )
            return

        updated = await self.database.update_webtoon(interaction.guild_id, name, chapter, status)

        if not updated:
            await interaction.response.send_message(
                f"❌ `{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_webtoon_message(interaction.guild_id, interaction.channel_id)

        await interaction.response.send_message(
            f"✅ **{name}** mis à jour — " f"chapitre `{chapter}` • `{status}`.",
            ephemeral=True,
        )
