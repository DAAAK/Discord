import random

import discord

from database.repositories.playlists.favorites import FAVORITES

from ..models import MusicTrack

# « /play favoris » : les favoris du serveur (bouton ❤️ du lecteur) plutôt qu'une recherche
WORDS = {"favoris", "favori", "favorites", "favs", "❤️", FAVORITES.lower()}
NOTICE_SECONDS = 8


def is_favorites(text: str) -> bool:
    return " ".join(text.split()).lower() in WORDS


class FavoritesPlayMixin:

    async def play_favorites(self, interaction: discord.Interaction) -> None:
        """Ajoute tous les favoris à la file, mélangés (le bouton Random reste là pour l'ordre)."""
        guild = interaction.guild
        rows = await self.bot.database.get_favorites(guild.id)

        if not rows:
            await interaction.edit_original_response(
                content="📭 Aucun favori pour l'instant : clique ❤️ sous le lecteur pour en ajouter.")
            return

        tracks = [MusicTrack(query=row["url"], title=row["title"], webpage_url=row["url"], thumbnail=row["thumbnail"],
                             duration=row["duration"], uploader=row["uploader"] or "Inconnu",
                             requester_id=interaction.user.id) for row in rows]
        random.shuffle(tracks)

        state = self.get_state(guild.id)
        state.text_channel_id = interaction.channel_id
        state.playlist_mode = True
        state.shuffle_enabled = True
        state.queue.extend(tracks)

        if state.current is None and not (guild.voice_client.is_playing() or guild.voice_client.is_paused()):
            await self.play_next(guild)
        else:
            await self.update_player_message(guild)

        message = await interaction.edit_original_response(
            content=f"❤️ **{FAVORITES}** : {len(tracks)} son(s) ajouté(s) au lecteur.")
        await message.delete(delay=NOTICE_SECONDS)
