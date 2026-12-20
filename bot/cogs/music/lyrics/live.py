"""Paroles en direct : la page éphémère est modifiée au moment où chaque ligne commence, et passe
toute seule au morceau suivant. Discord n'autorise à modifier une réponse que pendant 15 minutes."""
import time

import discord

from .lrclib import find_lyrics
from .page import LIFETIME, LyricsPage
from .render import lyrics_embed, seconds_to_next_line

MIN_WAIT, MAX_WAIT = 1.0, 5.0  # pas plus d'une modification par seconde ; la barre avance au moins toutes les 5 s
IDLE_WAIT = 5.0  # paroles introuvables ou non synchronisées : la barre avance quand même
IDLE_STOP = 20.0  # plus rien en cours depuis 20 s : la page s'arrête


def playing_position(guild: discord.Guild, track) -> float | None:
    """Position dans `track`, ou None s'il est encore en chargement (le son en cours est l'ancien)."""
    voice = guild.voice_client
    source = voice.source if voice is not None else None
    return source.position if source is not None and getattr(source, "track", None) is track else None


async def follow_lyrics(cog, guild: discord.Guild, interaction: discord.Interaction, page: LyricsPage) -> None:
    started, idle_since, track, lyrics = time.monotonic(), None, None, None

    try:
        while time.monotonic() - started < LIFETIME:
            current = cog.get_state(guild.id).current

            if current is None:  # entre deux morceaux, ou fin de la file
                idle_since = idle_since or time.monotonic()
                if time.monotonic() - idle_since > IDLE_STOP:
                    await interaction.edit_original_response(content="⏹️ Plus de musique en cours.", embed=None,
                                                             view=None)
                    return
                await page.pause(MIN_WAIT)
                continue
            idle_since = None

            if current is not track:  # nouveau morceau : ses paroles à lui
                track = current
                lyrics = await find_lyrics(track.title, track.uploader, track.duration)
                page.starts = [start for start, _ in lyrics.synced] if lyrics else []
                page.sent_position = lambda followed=track: playing_position(guild, followed)

            position = playing_position(guild, track)
            heard = page.heard(position or 0)
            embed = lyrics_embed(track, lyrics, heard)
            if page.starts:
                offset = f" • décalage {page.offset:+.1f} s".replace(".", ",") if page.offset else ""
                embed.set_footer(text=f"🎙️ Synchro : clique quand tu entends une ligne commencer{offset}")
            await interaction.edit_original_response(content=None, embed=embed, view=page)

            if position is None:
                wait = MIN_WAIT  # son en chargement
            elif lyrics and lyrics.synced:
                wait = seconds_to_next_line(lyrics.synced, heard) or MAX_WAIT
            else:
                wait = IDLE_WAIT
            await page.pause(min(MAX_WAIT, max(MIN_WAIT, wait)))

        await interaction.edit_original_response(
            content="⏱️ Discord limite cette page à 15 minutes : reclique sur **Paroles** pour continuer.",
            embed=None, view=None)
    except discord.HTTPException:
        pass  # page fermée par le membre, ou interaction expirée : on arrête simplement
    finally:
        page.stop()
