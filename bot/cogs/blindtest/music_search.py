"""Morceaux du mode paroles : les « Titres » de YouTube Music.

Ce sont les pistes audio officielles (version album), celles sur lesquelles LRCLIB cale ses paroles :
la musique se coupe alors au bon moment. Un clip YouTube a souvent une intro ou des scènes en plus,
qui décalent tout. Si YouTube Music ne répond pas, on revient à la recherche YouTube habituelle.
"""
import asyncio
import random
import urllib.parse

import yt_dlp

from .answers import song_key
from .song import Song
from .tracks import CANDIDATES, SEARCH_OPTIONS, songs_from_theme

MUSIC_SEARCH = "https://music.youtube.com/search?q={}#songs"


def _music_search(query: str) -> list[Song]:
    with yt_dlp.YoutubeDL({**SEARCH_OPTIONS, "playlistend": CANDIDATES}) as ydl:
        info = ydl.extract_info(MUSIC_SEARCH.format(urllib.parse.quote(query)), download=False)

    songs, seen = [], set()
    for entry in (info or {}).get("entries") or []:
        # Pas de durée ni d'artiste ici : yt-dlp les donne à l'extraction (prepare_lyrics les vérifie)
        if entry and str(entry.get("url", "")).startswith("http") and entry.get("title"):
            if song_key(entry["title"]) not in seen:
                seen.add(song_key(entry["title"]))
                songs.append(Song(entry["title"], entry["url"]))
    return songs


async def search_songs(query: str, suffix: str, lyrics: bool, artist: bool = False) -> list[Song]:
    """Mode paroles : YouTube Music d'abord. Sinon (ou s'il ne trouve rien) : recherche YouTube."""
    if lyrics:
        try:
            songs = await asyncio.to_thread(_music_search, query)
        except yt_dlp.utils.DownloadError as error:
            print(f"⚠️ Blind test paroles : YouTube Music indisponible ({str(error)[:80]}), recherche YouTube.")
            songs = []
        if songs:
            return random.sample(songs, len(songs))
    return await songs_from_theme(query, suffix, artist=artist)
