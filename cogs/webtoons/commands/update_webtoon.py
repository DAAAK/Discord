import discord
from discord import app_commands

import config

from cogs.webtoons.autocomplete import WebtoonAutocompleteMixin
from utils.checks import has_required_role, channel_only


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
    @has_required_role()
    @channel_only(config.WEBTOON_CHANNEL_ID)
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

        updated = await self.database.update_webtoon(name, chapter, status)

        if not updated:
            await interaction.response.send_message(
                f"❌ `{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_webtoon_message()

        await interaction.response.send_message(
            f"✅ **{name}** mis à jour — " f"chapitre `{chapter}` • `{status}`.",
            ephemeral=True,
        )
