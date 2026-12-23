import discord

from ..player.state import GuildMusicState


class PlayerEmbedMixin:

    def create_player_embed(
        self,
        state: GuildMusicState,
    ) -> discord.Embed:

        track = state.current

        if track is None:

            embed = discord.Embed(
                title="🎵 K.R.O.T.E Music",
                description="Aucune musique en cours.",
                color=discord.Color.dark_grey(),
            )

            embed.set_footer(text="Utilise /jouer (ou /play) pour lancer une musique")

            return embed

        embed = discord.Embed(
            title="🎧 Lecture en cours",
            color=discord.Color.blurple(),
        )

        if track.webpage_url:
            embed.description = f"### [{track.title}]" f"({track.webpage_url})"
        else:
            embed.description = f"### {track.title}"

        embed.add_field(name="🎤 Artiste", value=track.uploader, inline=True)

        embed.add_field(
            name="⏱️ Durée",
            value=self.format_duration(track.duration),
            inline=True,
        )

        if track.is_dj_track:
            requester_text = "🎧 Sélection DJ"
        else:
            requester_text = f"<@{track.requester_id}>"

        embed.add_field(name="👤 Source", value=requester_text, inline=True)

        if track.is_dj_track and track.dj_seed_title:
            embed.add_field(
                name="🎯 Basé sur",
                value=track.dj_seed_title,
                inline=True,
            )

        embed.add_field(
            name="📜 File d'attente",
            value=(f"{len(state.queue)} morceau(x)"),
            inline=True,
        )

        embed.add_field(
            name="🎧 DJ Mode",
            value=("🟢 ON" if state.dj_mode else "⚫ OFF"),
            inline=True,
        )

        if state.queue:

            next_track = state.queue[0]

            embed.add_field(
                name="⏭️ À suivre",
                value=next_track.title,
                inline=True,
            )

        if track.thumbnail:
            embed.set_image(url=track.thumbnail)

        embed.set_footer(text="K.R.O.T.E Music Player")

        return embed
