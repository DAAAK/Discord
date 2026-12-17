import discord

from cogs.twitch.notifications.embeds import build_live_embed


class TwitchNotificationsMixin:

    # =====================================================
    # NOTIFICATION
    # =====================================================

    async def send_live_notification(
        self,
        channel: discord.TextChannel,
        discord_user_id: int,
        twitch_username: str,
        stream: dict,
    ) -> None:

        member = channel.guild.get_member(discord_user_id)

        mention = member.mention if member else f"<@{discord_user_id}>"

        embed = build_live_embed(twitch_username, stream, mention)

        view = discord.ui.View()

        view.add_item(
            discord.ui.Button(
                label="Regarder le live",
                emoji="🟣",
                style=discord.ButtonStyle.link,
                url=("https://www.twitch.tv/" f"{twitch_username}"),
            )
        )

        await channel.send(
            content=(f"🔴 {mention} est maintenant " f"en live !"),
            embed=embed,
            view=view,
        )
