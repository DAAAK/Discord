import discord

from ..models import MusicTrack


class HistoryRecordMixin:

    async def record_history(self, guild: discord.Guild, track: MusicTrack) -> None:
        """Note un morceau qui vient de démarrer dans le vocal (bouton Historique du lecteur).
        Une erreur ici ne coupe pas la musique."""
        try:
            await self.bot.database.add_music_history(
                guild.id, track.title, track.webpage_url, track.uploader, track.duration,
                track.requester_id, track.is_dj_track,
            )
        except Exception as error:
            print(f"⚠️ Historique musique : {error}")
