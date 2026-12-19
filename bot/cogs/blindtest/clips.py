"""Trouver un extrait jouable et le préparer pour le vocal.

YouTube seulement : la recherche « même titre sur SoundCloud » de la musique trouve souvent un
autre morceau (ou un morceau protégé), et l'extrait ne correspondrait plus à la réponse attendue.
"""
import asyncio
from collections.abc import Iterator

import discord

import config
from cogs.music.constants import FFMPEG_OPTIONS
from cogs.music.ytdl import extract_stream_url

from .tracks import Song, clip_start

CLIP_SECONDS = 15  # durée de l'extrait joué
MAX_TRIES = 4  # morceaux illisibles d'affilée avant d'abandonner la partie


async def next_playable(pool: Iterator[Song]) -> tuple[Song, str] | None:
    """Le prochain morceau dont on obtient le flux audio, ou None (plus de morceaux / tous refusés)."""
    for _ in range(MAX_TRIES):
        song = next(pool, None)

        if song is None:
            return None

        try:
            return song, await asyncio.to_thread(extract_stream_url, song.url)
        except Exception as error:
            print(f"⚠️ Blind test : extrait illisible ({song.title}) : {str(error)[:120]}")

    return None


def clip_source(stream: str, song: Song) -> discord.FFmpegOpusAudio:
    before = f"-ss {clip_start(song.duration)} {FFMPEG_OPTIONS['before_options']}"
    options = f"-vn -t {CLIP_SECONDS}"

    return discord.FFmpegOpusAudio(stream, executable=config.FFMPEG_PATH, before_options=before, options=options)
