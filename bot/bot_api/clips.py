"""Clips Medal envoyés automatiquement (tools/medal-watcher, via le site qui a vérifié la clé d'envoi).

POST /clips/upload?guild=&user=&seconds=&title=&game=  (corps : la vidéo mp4) → {url, channel}
Les refus (module coupé, pas de salon…) reviennent en 400 avec le message à afficher.
"""
import os
import tempfile

import discord
from aiohttp import web

from bot_api.keys import BOT
from services.clips.errors import ClipError
from services.clips.upload import post_upload
from services.i18n import t

routes = web.RouteTableDef()
MAX_BYTES = 100 * 1024 * 1024  # la plus grande limite d'envoi de Discord
CHUNK = 1024 * 1024


async def _member(bot, query) -> tuple[discord.Guild, discord.Member]:
    try:
        guild_id, user_id = int(query["guild"]), int(query["user"])
    except (KeyError, ValueError):
        raise ValueError("Paramètres guild et user attendus") from None
    guild = bot.get_guild(guild_id)
    if guild is None:
        raise LookupError("Le bot n'est pas sur ce serveur")
    try:
        return guild, guild.get_member(user_id) or await guild.fetch_member(user_id)
    except discord.HTTPException:
        raise LookupError("Membre introuvable sur ce serveur") from None


async def _save(request: web.Request) -> tuple[str, int]:
    """La vidéo reçue, écrite morceau par morceau dans un fichier temporaire."""
    descriptor, path = tempfile.mkstemp(prefix="upload_", suffix=".mp4")
    size = 0
    with os.fdopen(descriptor, "wb") as file:
        async for chunk in request.content.iter_chunked(CHUNK):
            size += len(chunk)
            if size > MAX_BYTES:
                file.close()
                os.remove(path)
                raise ValueError("Vidéo trop lourde (100 Mo maximum)")
            file.write(chunk)
    if size == 0:
        os.remove(path)
        raise ValueError("Vidéo vide")
    return path, size


@routes.post("/clips/upload")
async def upload(request: web.Request) -> web.Response:
    bot = request.app[BOT]
    try:
        seconds = float(request.query.get("seconds", ""))
    except ValueError:
        raise ValueError("Durée (seconds) attendue") from None
    guild, member = await _member(bot, request.query)

    path, size = await _save(request)
    try:
        message = await post_upload(bot, guild, member, path, size, seconds,
                                    request.query.get("title", ""), request.query.get("game", ""))
    except ClipError as error:
        language = await bot.guild_settings.language(guild.id)
        return web.json_response({"error": t(language, error.key, **error.values)}, status=400)
    finally:
        os.remove(path)
    return web.json_response({"url": message.jump_url, "channel": message.channel.name})
