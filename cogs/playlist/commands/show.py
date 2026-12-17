import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..autocomplete import guild_playlist_autocomplete


class PlaylistShowCommand:

    # =========================================================
    # SHOW
    # =========================================================

    @app_commands.command(
        name="playlist-show",
        description="Affiche le contenu d'une playlist.",
    )
    @app_commands.describe(
        playlist="Nom de la playlist",
    )
    @app_commands.autocomplete(playlist=guild_playlist_autocomplete)
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_show(
        self,
        interaction: discord.Interaction,
        playlist: str,
    ) -> None:

        if interaction.guild is None:
            return

        db_playlist = await self.db.get_guild_playlist(
            interaction.guild.id,
            playlist,
        )

        if db_playlist is None:
            await interaction.response.send_message(
                "❌ Cette playlist n'existe pas.",
                ephemeral=True,
            )
            return

        tracks = await self.db.get_playlist_tracks(db_playlist["id"])

        if not tracks:
            await interaction.response.send_message(
                f"📭 **{db_playlist['name']}** est vide.",
                ephemeral=True,
            )
            return

        music = self.get_music_cog()

        lines = []

        for track in tracks[:20]:

            duration = (
                music.format_duration(track["duration"]) if music is not None else "?"
            )

            lines.append(
                f"`{track['position']}.` " f"**{track['title']}** " f"`{duration}`"
            )

        if len(tracks) > 20:
            lines.append(f"\n… et {len(tracks) - 20} autre(s).")

        embed = discord.Embed(
            title=f"🎵 {db_playlist['name']}",
            description="\n".join(lines),
            color=discord.Color.blurple(),
        )

        embed.set_footer(text=f"{len(tracks)} morceau(x)")

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True,
        )
