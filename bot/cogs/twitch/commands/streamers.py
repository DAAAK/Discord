import discord

from discord import app_commands


class StreamersMixin:

    # =====================================================
    # /STREAMERS
    # =====================================================

    @app_commands.command(
        name="streamers", description="Affiche les streamers enregistrés."
    )
    async def streamers(
        self,
        interaction: discord.Interaction,
    ) -> None:

        await interaction.response.defer()

        streamers = await self.database.get_guild_streamers(interaction.guild_id)

        if not streamers:

            await interaction.followup.send("🟣 Aucun streamer enregistré.")

            return

        if interaction.guild is None:

            await interaction.followup.send(
                "❌ Cette commande doit être utilisée " "dans un serveur.",
                ephemeral=True,
            )

            return

        embed = discord.Embed(
            title="🟣 Streamers",
            color=discord.Color.purple(),
        )

        for (
            discord_user_id,
            twitch_username,
            last_live_status,
        ) in streamers:

            member = interaction.guild.get_member(discord_user_id)

            if member:
                discord_name = member.mention
            else:
                discord_name = f"<@{discord_user_id}>"

            try:

                stream = await self.twitch_service.get_stream(twitch_username)

                is_live = stream is not None

            except Exception as error:

                print(f"⚠️ Twitch /streamers " f"{twitch_username}: {error}")

                is_live = bool(last_live_status)

            status = "🟢 **LIVE**" if is_live else "🔴 Offline"

            embed.add_field(
                name=twitch_username,
                value=(f"{discord_name}\n" f"{status}"),
                inline=True,
            )

        await interaction.followup.send(embed=embed)
