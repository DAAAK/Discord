"""Trouver un extrait jouable et le préparer pour le vocal.

YouTube seulement : la recherche « même titre sur SoundCloud » de la musique trouve souvent un
autre morceau (ou un morceau protégé), et l'extrait ne correspondrait plus à la réponse attendue.
"""
import asyncio
from collections.abc import Iterator

import discord

from cogs.music.source import YtdlAudio
from cogs.music.ytdl import extract_stream, stream_duration

from .catalog import ALL_TITLES
from .song import Song
from .tracks import clip_start
from .verify import next_song

CLIP_SECONDS = 15  # durée de l'extrait joué
MAX_TRIES = 4  # morceaux illisibles d'affilée avant d'abandonner la partie
STARTUP_CHECK = 3  # secondes : le son passe-t-il vraiment ? (yt-dlp démarre, puis télécharge)


async def next_playable(pool: Iterator[Song]) -> tuple[Song, dict] | None:
    """Le prochain morceau que yt-dlp sait extraire, ou None (plus de morceaux / tous refusés)."""
    for _ in range(MAX_TRIES):
        song = await next_song(pool, ALL_TITLES)  # catalogues : la bonne vidéo, vérifiée

        if song is None:
            return None

        try:
            info = await asyncio.to_thread(extract_stream, song.url)
            song.duration = song.duration or stream_duration(info)  # catalogues : durée connue seulement ici
        except Exception as error:
            print(f"⚠️ Blind test : extrait illisible ({song.title}) : {str(error)[:120]}")
            continue

        return song, info

    return None


def clip_source(info: dict, song: Song) -> discord.FFmpegOpusAudio:
    # -ss avant l'entrée : FFmpeg lit le flux de yt-dlp jusqu'au début de l'extrait, puis le joue
    return YtdlAudio(info, before_options=f"-ss {clip_start(song.duration)}", options=f"-vn -t {CLIP_SECONDS}")


async def play_next(voice: discord.VoiceClient, pool: Iterator[Song]) -> Song | None:
    """Lance le prochain extrait et vérifie qu'il joue vraiment. YouTube refuse parfois (403) un lien
    au moment du téléchargement : on redemande alors un lien neuf pour le même morceau, une fois."""
    for _ in range(MAX_TRIES):
        playable = await next_playable(pool)

        if playable is None:
            return None

        song, info = playable

        for attempt in range(2):
            voice.play(clip_source(info, song))
            await asyncio.sleep(STARTUP_CHECK)

            if voice.is_playing():
                return song
            if attempt == 0:
                try:
                    info = await asyncio.to_thread(extract_stream, song.url)
                except Exception:
                    break

        print(f"⚠️ Blind test : l'extrait ne démarre pas ({song.title}), morceau suivant.")

    return None
