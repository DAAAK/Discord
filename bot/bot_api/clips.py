"""Clips Medal pour la page « Clips » du site (le site a déjà vérifié que c'est un membre du serveur).

GET  /clips/resolve?url=…  → {title, duration, video, uploader} : le lecteur affiche la vidéo
POST /clips/post {guild, user, url, start, end, title?} → {url, channel} : coupé et posté
Les refus (lien, durée, limite du jour…) reviennent en 400 avec le message à afficher.
"""
import asyncio

import discord
from aiohttp import web

from bot_api.keys import BOT
from services.clips.errors import ClipError
from services.clips.medal import resolve
from services.clips.post import post_clip
from services.i18n import t

routes = web.RouteTableDef()


def _refusal(error: ClipError, language: str) -> web.Response:
    return web.json_response({"error": t(language, error.key, **error.values)}, status=400)


@routes.get("/clips/resolve")
async def resolve_clip(request: web.Request) -> web.Response:
    language = request.query.get("lang", "fr")
    try:
        clip = await asyncio.to_thread(resolve, request.query.get("url", ""))
    except ClipError as error:
        return _refusal(error, language)
    return web.json_response({"title": clip.title, "duration": clip.duration, "video": clip.video,
                              "uploader": clip.uploader})


@routes.post("/clips/post")
async def post(request: web.Request) -> web.Response:
    bot = request.app[BOT]
    body = await request.json() if request.can_read_body else {}
    try:
        guild_id, user_id = int(body["guild"]), int(body["user"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Paramètres guild et user attendus") from None

    guild = bot.get_guild(guild_id)
    if guild is None:
        raise LookupError("Le bot n'est pas sur ce serveur")
    try:
        member = guild.get_member(user_id) or await guild.fetch_member(user_id)
    except discord.HTTPException:
        raise LookupError("Membre introuvable sur ce serveur") from None

    language = await bot.guild_settings.language(guild_id)
    try:
        message = await post_clip(bot, guild, member, str(body.get("url", "")), body.get("start", ""),
                                  body.get("end", ""), body.get("title") or None)
    except ClipError as error:
        return _refusal(error, language)
    return web.json_response({"url": message.jump_url, "channel": message.channel.name})
