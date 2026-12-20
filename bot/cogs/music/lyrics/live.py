"""Paroles en direct : la page éphémère est modifiée au moment où chaque ligne commence, et passe
toute seule au morceau suivant. Discord n'autorise à modifier une réponse que pendant 15 minutes."""
import asyncio
import time

import discord

from .lrclib import find_lyrics
from .render import lyrics_embed, seconds_to_next_line

LIFETIME = 14 * 60  # marge avant les 15 minutes de Discord
LEAD = 0.3  # la ligne s'affiche un poil en avance (délai d'affichage de Discord)
MIN_WAIT, MAX_WAIT = 1.0, 5.0  # pas plus d'une modification par seconde ; la barre avance au moins toutes les 5 s
IDLE_WAIT = 5.0  # paroles introuvables ou non synchronisées : la barre avance quand même
IDLE_STOP = 20.0  # plus rien en cours depuis 20 s : la page s'arrête


def playing_position(guild: discord.Guild, track) -> float | None:
    """Position dans `track`, ou None s'il est encore en chargement (le son en cours est l'ancien)."""
    voice = guild.voice_client
    source = voice.source if voice is not None else None
    return source.position if source is not None and getattr(source, "track", None) is track else None


async def follow_lyrics(cog, guild: discord.Guild, interaction: discord.Interaction) -> None:
    started, idle_since, track, lyrics = time.monotonic(), None, None, None

    try:
        while time.monotonic() - started < LIFETIME:
            current = cog.get_state(guild.id).current

            if current is None:  # entre deux morceaux, ou fin de la file
                idle_since = idle_since or time.monotonic()
                if time.monotonic() - idle_since > IDLE_STOP:
                    await interaction.edit_original_response(content="⏹️ Plus de musique en cours.", embed=None)
                    return
                await asyncio.sleep(MIN_WAIT)
                continue
            idle_since = None

            if current is not track:  # nouveau morceau : ses paroles à lui
                track = current
                lyrics = await find_lyrics(track.title, track.uploader, track.duration)

            position = playing_position(guild, track)
            shown = (position or 0) + LEAD
            await interaction.edit_original_response(content=None, embed=lyrics_embed(track, lyrics, shown))

            if position is None:
                wait = MIN_WAIT  # son en chargement
            elif lyrics and lyrics.synced:
                wait = seconds_to_next_line(lyrics.synced, shown) or MAX_WAIT
            else:
                wait = IDLE_WAIT
            await asyncio.sleep(min(MAX_WAIT, max(MIN_WAIT, wait)))

        await interaction.edit_original_response(
            content="⏱️ Discord limite cette page à 15 minutes : reclique sur **Paroles** pour continuer.", embed=None)
    except discord.HTTPException:
        pass  # page fermée par le membre, ou interaction expirée : on arrête simplement
