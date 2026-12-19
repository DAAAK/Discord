import discord


class TwitchStatusMixin:

    async def check_streamer_status(
        self,
        channel: discord.TextChannel,
        discord_user_id: int,
        twitch_username: str,
        last_live_status,
    ) -> None:

        try:

            stream = await self.twitch_service.get_stream(twitch_username)

            is_live = stream is not None
            was_live = bool(last_live_status)

            # =====================================
            # OFFLINE -> LIVE
            # =====================================

            if is_live and not was_live:

                await self.send_live_notification(
                    channel,
                    discord_user_id,
                    twitch_username,
                    stream,
                )

                await self.database.update_live_status(
                    channel.guild.id,
                    discord_user_id,
                    True,
                )

                print(f"🟣 {twitch_username} " f"est maintenant LIVE.")

            # =====================================
            # LIVE -> OFFLINE
            # =====================================

            elif not is_live and was_live:

                await self.database.update_live_status(
                    channel.guild.id,
                    discord_user_id,
                    False,
                )

                print(f"⚫ {twitch_username} " f"est maintenant OFFLINE.")

        except Exception as error:

            print("❌ Erreur vérification Twitch " f"{twitch_username}: {error}")
