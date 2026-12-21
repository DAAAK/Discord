"""Autocomplétion de /play : les morceaux que YouTube trouve pendant qu'on tape (« kaaris » → ses sons).

Discord laisse 3 s pour répondre et envoie une demande à chaque touche. Pour ne pas interroger
YouTube à chaque lettre (et passer pour un robot) : on attend que le membre arrête de taper, la
recherche est « à plat » (~1 s, sans ouvrir chaque vidéo) et les résultats restent en cache.
Choisir une suggestion envoie l'URL de la vidéo à /play ; ne rien choisir envoie le texte tapé.
"""
import asyncio
import time

import discord
import yt_dlp
from discord import app_commands

from .cookies import with_cookies
from .formatting import format_duration

RESULTS = 8
MIN_LENGTH = 2  # pas de recherche pour une seule lettre
TYPING_PAUSE = 0.35  # secondes sans nouvelle touche avant de chercher
SEARCH_TIMEOUT = 2.2  # la réponse doit partir avant les 3 s de Discord
CACHE_SECONDS, CACHE_SIZE = 600, 300
NAME_LIMIT = 100  # limite Discord pour le nom et la valeur d'un choix

SEARCH_OPTIONS = with_cookies({"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True})

_cache: dict[str, tuple[float, list[tuple[str, str]]]] = {}
_latest: dict[int, str] = {}  # dernière saisie de chaque membre


def choice_name(entry: dict) -> str:
    """« Titre — Chaîne (3:45) », coupé à 100 caractères en gardant la durée."""
    duration = f" ({format_duration(entry['duration'])})" if entry.get("duration") else ""
    title = entry.get("title") or "?"
    author = entry.get("channel") or entry.get("uploader")
    text = f"{title} — {author}" if author else title
    if len(text) + len(duration) > NAME_LIMIT:
        text = text[:NAME_LIMIT - len(duration) - 1].rstrip() + "…"
    return text + duration


def search(query: str) -> list[tuple[str, str]]:
    """(nom affiché, URL) des premiers résultats YouTube."""
    with yt_dlp.YoutubeDL(SEARCH_OPTIONS) as ydl:
        info = ydl.extract_info(f"ytsearch{RESULTS}:{query}", download=False) or {}

    results = []
    for entry in info.get("entries") or []:
        if not entry or entry.get("ie_key", "Youtube") != "Youtube":  # chaînes et playlists : pas un son
            continue
        url = entry.get("url") or (entry.get("id") and f"https://www.youtube.com/watch?v={entry['id']}")
        if url and len(url) <= NAME_LIMIT and entry.get("live_status") != "is_live":
            results.append((choice_name(entry), url))
    return results


def _cached(key: str) -> list[tuple[str, str]] | None:
    hit = _cache.get(key)
    return hit[1] if hit and time.monotonic() - hit[0] < CACHE_SECONDS else None


def _remember(key: str, results: list[tuple[str, str]]) -> None:
    if len(_cache) >= CACHE_SIZE:
        del _cache[min(_cache, key=lambda k: _cache[k][0])]
    _cache[key] = (time.monotonic(), results)


async def play_suggestions(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    query = " ".join(current.split())
    if len(query) < MIN_LENGTH or query.startswith(("http://", "https://")):
        return []

    key = query.lower()
    if "favoris".startswith(key):  # « fa », « fav »… : les favoris du serveur (bouton ❤️ du lecteur)
        return [app_commands.Choice(name="❤️ Favoris du serveur", value="favoris")]
    results = _cached(key)
    if results is None:
        user_id = interaction.user.id
        _latest[user_id] = key
        await asyncio.sleep(TYPING_PAUSE)
        if _latest.get(user_id) != key:  # il a continué à taper : seule la dernière saisie compte
            return []
        task = asyncio.create_task(asyncio.to_thread(search, query))
        # Trop lente pour cette fois : elle finit en fond et remplit le cache pour la prochaine touche
        task.add_done_callback(lambda done: done.cancelled() or done.exception() or _remember(key, done.result()))
        try:
            results = await asyncio.wait_for(asyncio.shield(task), SEARCH_TIMEOUT)
        except asyncio.TimeoutError:
            return []
        except Exception as error:
            print(f"⚠️ Autocomplétion /play : {str(error)[:120]}")
            return []
        finally:
            if _latest.get(user_id) == key:
                del _latest[user_id]

    return [app_commands.Choice(name=name, value=url) for name, url in results]
