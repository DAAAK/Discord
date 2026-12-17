import discord

import config

from cogs.webtoons.views import WebtoonView


class WebtoonMessageMixin:

    # =====================================================
    # REFRESH WEBTOON MESSAGE
    # =====================================================

    async def refresh_webtoon_message(self) -> None:

        channel = self.bot.get_channel(config.WEBTOON_CHANNEL_ID)

        if channel is None:
            try:
                channel = await self.bot.fetch_channel(config.WEBTOON_CHANNEL_ID)
            except discord.HTTPException as error:
                print(f"❌ Impossible de récupérer " f"le salon Webtoons : {error}")
                return

        try:
            message = await channel.fetch_message(config.WEBTOON_MESSAGE_ID)

        except discord.NotFound:
            print("❌ Le message Webtoons permanent " "n'existe plus.")
            return

        except discord.HTTPException as error:
            print(f"❌ Impossible de récupérer " f"le message Webtoons : {error}")
            return

        webtoons = await self.database.get_all_webtoons()

        if not webtoons:
            embed = discord.Embed(
                title="📚 Webtoons",
                description="*Aucun webtoon enregistré.*",
                color=discord.Color.blue(),
            )

            await message.edit(embed=embed, view=None)

            return

        self.webtoon_view = WebtoonView(webtoons=webtoons)

        await message.edit(
            embed=self.webtoon_view.create_embed(), view=self.webtoon_view
        )
