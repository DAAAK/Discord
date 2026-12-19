import discord

from ..models import MusicTrack


class TrackEmbedMixin:

    # =========================================================
    # EMBED TRACK
    # =========================================================

    def create_track_embed(
        self,
        track: MusicTrack,
        title: str,
    ) -> discord.Embed:

        embed = discord.Embed(
            title=title,
            color=discord.Color.blurple(),
        )

        if track.webpage_url:

            embed.description = f"[{track.title}]" f"({track.webpage_url})"

        else:

            embed.description = f"**{track.title}**"

        embed.add_field(
            name="Artiste",
            value=track.uploader,
            inline=True,
        )

        embed.add_field(
            name="Durée",
            value=self.format_duration(track.duration),
            inline=True,
        )

        embed.add_field(
            name="Demandé par",
            value=f"<@{track.requester_id}>",
            inline=True,
        )

        if track.thumbnail:

            embed.set_thumbnail(url=track.thumbnail)

        return embed
