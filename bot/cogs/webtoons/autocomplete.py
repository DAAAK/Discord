import discord
from discord import app_commands


class WebtoonAutocompleteMixin:

    # =====================================================
    # AUTOCOMPLETE WEBTOON
    # =====================================================

    async def webtoon_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:

        webtoons = await self.database.get_all_webtoons(interaction.guild_id)

        current = current.lower()

        return [
            app_commands.Choice(name=name, value=name)
            for name, _, _ in webtoons
            if current in name.lower()
        ][:25]

    # =====================================================
    # AUTOCOMPLETE STATUS
    # =====================================================

    async def status_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:

        current = current.lower()

        return [
            app_commands.Choice(name=status, value=status)
            for status in self.STATUSES
            if current in status.lower()
        ]
