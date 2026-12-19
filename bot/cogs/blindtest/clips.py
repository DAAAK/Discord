"""Trouver un extrait jouable et le préparer pour le vocal.

YouTube seulement : la recherche « même titre sur SoundCloud » de la musique trouve souvent un
autre morceau (ou un morceau protégé), et l'extrait ne correspondrait plus à la réponse attendue.
"""
import asyncio
from collections.abc import Iterator

import aiohttp
import discord

import config
from cogs.music.constants import FFMPEG_OPTIONS
from cogs.music.ffmpeg_input import ffmpeg_input_options, supports_request_size
from cogs.music.ytdl import extract_stream_details

from .catalog import ALL_TITLES
from .song import Song
from .tracks import clip_start
from .verify import next_song

CLIP_SECONDS = 15  # durée de l'extrait joué
MAX_TRIES = 4  # morceaux illisibles d'affilée avant d'abandonner la partie
STARTUP_CHECK = 2  # secondes : le son passe-t-il vraiment ?
PROBE_TIMEOUT = aiohttp.ClientTimeout(total=8)


async def stream_answers(url: str, headers: dict[str, str]) -> bool:
    """Le flux répond-il vraiment ? Mieux vaut le savoir avant d'annoncer la manche (sinon 25 s de
    silence). Sans `-request_size`, FFmpeg demande tout le fichier : on teste la même requête."""
    wanted = "bytes=0-1023" if supports_request_size() else "bytes=0-"

    try:
        async with aiohttp.ClientSession(timeout=PROBE_TIMEOUT) as session:
            async with session.get(url, headers={**headers, "Range": wanted}) as response:
                return response.status in (200, 206)
    except (aiohttp.ClientError, asyncio.TimeoutError):
        return False


async def next_playable(pool: Iterator[Song]) -> tuple[Song, str, dict[str, str]] | None:
    """Le prochain morceau dont le flux audio répond, ou None (plus de morceaux / tous refusés)."""
    for _ in range(MAX_TRIES):
        song = await next_song(pool, ALL_TITLES)  # catalogues : la bonne vidéo, vérifiée

        if song is None:
            return None

        try:
            stream, headers, duration = await asyncio.to_thread(extract_stream_details, song.url)
            song.duration = song.duration or duration  # catalogues : durée connue seulement ici
        except Exception as error:
            print(f"⚠️ Blind test : extrait illisible ({song.title}) : {str(error)[:120]}")
            continue

        if await stream_answers(stream, headers):
            return song, stream, headers

        print(f"⚠️ Blind test : flux refusé à la lecture ({song.title}), morceau suivant.")

    return None


def clip_source(stream: str, headers: dict[str, str], song: Song) -> discord.FFmpegOpusAudio:
    before = f"-ss {clip_start(song.duration)} {ffmpeg_input_options(headers)} {FFMPEG_OPTIONS['before_options']}"
    options = f"-vn -t {CLIP_SECONDS}"

    return discord.FFmpegOpusAudio(stream, executable=config.FFMPEG_PATH, before_options=before, options=options)


async def play_next(voice: discord.VoiceClient, pool: Iterator[Song]) -> Song | None:
    """Lance le prochain extrait et vérifie qu'il joue vraiment. YouTube refuse parfois (403) un lien
    au moment où FFmpeg l'ouvre : on redemande alors un lien neuf pour le même morceau, une fois."""
    for _ in range(MAX_TRIES):
        playable = await next_playable(pool)

        if playable is None:
            return None

        song, stream, headers = playable

        for attempt in range(2):
            voice.play(clip_source(stream, headers, song))
            await asyncio.sleep(STARTUP_CHECK)

            if voice.is_playing():
                return song
            if attempt == 0:
                try:
                    stream, headers, _ = await asyncio.to_thread(extract_stream_details, song.url)
                except Exception:
                    break

        print(f"⚠️ Blind test : l'extrait ne démarre pas ({song.title}), morceau suivant.")

    return None
