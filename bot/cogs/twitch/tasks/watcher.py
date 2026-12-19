import discord

from discord.ext import tasks

from cogs.twitch.tasks.status import TwitchStatusMixin


class TwitchWatcherMixin(TwitchStatusMixin):

    # =====================================================
    # STREAM WATCHER
    # =====================================================

    async def notification_channel(self, guild_id: int) -> discord.TextChannel | None:
        """Salon choisi au /setup pour les lives, si le module Twitch est actif."""
        settings = self.bot.guild_settings

        if not await settings.is_enabled(guild_id, "twitch"):
            return None

        guild = self.bot.get_guild(guild_id)
        channel_id = await settings.channel_for(guild_id, "twitch")

        if guild is None or channel_id is None:
            return None

        channel = guild.get_channel(channel_id)

        return channel if isinstance(channel, discord.TextChannel) else None

    @tasks.loop(minutes=2)
    async def check_streamers(self) -> None:

        try:
            streamers = await self.database.get_all_streamers()

            for guild_id, discord_user_id, twitch_username, last_live_status in streamers:

                channel = await self.notification_channel(guild_id)

                # Pas de salon configuré : on ne met pas à jour le statut,
                # la notification partira dès que le salon sera choisi.
                if channel is None:
                    continue

                await self.check_streamer_status(
                    channel, discord_user_id, twitch_username, last_live_status
                )

        except Exception as error:
            print("❌ Erreur Twitch watcher : " f"{error}")

    # =====================================================
    # WAIT BOT
    # =====================================================

    @check_streamers.before_loop
    async def before_check_streamers(self) -> None:
        await self.bot.wait_until_ready()
