import discord

from discord import app_commands

import config
from utils.checks import channel_only


class PlaylistListCommand:

    # =========================================================
    # LIST
    # =========================================================

    @app_commands.command(
        name="playlists",
        description="Affiche tes playlists.",
    )
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlists(
        self,
        interaction: discord.Interaction,
    ) -> None:

        if interaction.guild is None:
            return

        playlists = await self.db.get_guild_playlists(
            interaction.guild.id,
        )

        if not playlists:
            await interaction.response.send_message(
                "📭 Aucune playlist sur ce serveur.",
                ephemeral=True,
            )
            return

        lines = []

        for playlist in playlists:

            count = playlist["trackcount"]

            lines.append(
                f"🎵 **{playlist['name']}** "
                f"• {count} morceau(x)\n"
                f"└ Créée par <@{playlist['userid']}>"
            )

        embed = discord.Embed(
            title="🎶 Playlists du serveur",
            description="\n\n".join(lines),
            color=discord.Color.blurple(),
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True,
        )
