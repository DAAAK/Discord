import discord

from cogs.webtoons.views import WebtoonView
from utils.permanent_message import upsert_permanent_message


class WebtoonMessageMixin:

    # =====================================================
    # REFRESH WEBTOON MESSAGE
    # =====================================================

    async def refresh_webtoon_message(
        self, guild_id: int, fallback_channel_id: int | None = None
    ) -> bool:
        """Met à jour (ou crée) la liste des webtoons dans le salon choisi au /setup."""

        webtoons = await self.database.get_all_webtoons(guild_id)

        if not webtoons:
            embed = discord.Embed(
                title="📚 Webtoons",
                description="*Aucun webtoon enregistré.*",
                color=discord.Color.blue(),
            )
            view = None

        else:
            view = WebtoonView(webtoons=webtoons)
            embed = view.create_embed()

        message = await upsert_permanent_message(
            self.bot, guild_id, "webtoons", embed, view, fallback_channel_id
        )

        return message is not None
