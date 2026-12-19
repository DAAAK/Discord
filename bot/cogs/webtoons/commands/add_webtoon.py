import discord
from discord import app_commands

from cogs.webtoons.autocomplete import WebtoonAutocompleteMixin
from utils.checks import requires_permissions, channel_only


class AddWebtoonMixin:

    # =====================================================
    # /ADD-WEBTOON
    # =====================================================

    @app_commands.command(name="add-webtoon", description="Ajoute un webtoon.")
    @app_commands.describe(
        name="Nom du webtoon", chapter="Chapitre actuel", status="Statut du webtoon"
    )
    @app_commands.autocomplete(status=WebtoonAutocompleteMixin.status_autocomplete)
    @requires_permissions(manage_guild=True)
    @channel_only("webtoons")
    async def add_webtoon(
        self,
        interaction: discord.Interaction,
        name: str,
        chapter: app_commands.Range[int, 0, 100000],
        status: str,
    ) -> None:

        name = name.strip()

        if status not in self.STATUSES:
            await interaction.response.send_message(
                "❌ Statut invalide. Utilise "
                "`To Read`, `On Going`, "
                "`Up to Date` ou `Done`.",
                ephemeral=True,
            )
            return

        added = await self.database.add_webtoon(interaction.guild_id, name, chapter, status)

        if not added:
            await interaction.response.send_message(
                f"❌ `{name}` existe déjà.", ephemeral=True
            )
            return

        await self.refresh_webtoon_message(interaction.guild_id, interaction.channel_id)

        await interaction.response.send_message(
            f"✅ **{name}** ajouté — " f"chapitre `{chapter}` • `{status}`.",
            ephemeral=True,
        )
