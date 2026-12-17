import discord

from discord.ext import tasks

import config

from cogs.twitch.tasks.status import TwitchStatusMixin


class TwitchWatcherMixin(TwitchStatusMixin):

    # =====================================================
    # STREAM WATCHER
    # =====================================================

    @tasks.loop(minutes=2)
    async def check_streamers(
        self,
    ) -> None:

        try:

            streamers = await self.database.get_all_streamers()

            if not streamers:
                return

            guild = self.bot.get_guild(config.GUILD_ID)

            if guild is None:
                return

            channel = guild.get_channel(config.TWITCH_NOTIFICATIONS_CHANNEL_ID)

            if not isinstance(
                channel,
                discord.TextChannel,
            ):
                print(
                    "⚠️ Salon Twitch introuvable : "
                    f"{config.TWITCH_NOTIFICATIONS_CHANNEL_ID}"
                )

                return

            for (
                discord_user_id,
                twitch_username,
                last_live_status,
            ) in streamers:

                await self.check_streamer_status(
                    channel,
                    discord_user_id,
                    twitch_username,
                    last_live_status,
                )

        except Exception as error:

            print("❌ Erreur Twitch watcher : " f"{error}")

    # =====================================================
    # WAIT BOT
    # =====================================================

    @check_streamers.before_loop
    async def before_check_streamers(
        self,
    ) -> None:

        await self.bot.wait_until_ready()
