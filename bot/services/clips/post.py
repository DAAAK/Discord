"""Poster un passage de clip Medal : mêmes règles pour /clip et pour le site."""
import asyncio
import os

import discord
from discord.utils import escape_markdown

from services.i18n import t

from .encode import cut
from .errors import ClipError
from .medal import clock, parse_time, resolve

WORK = asyncio.Lock()  # un clip à la fois : l'encodage occupe tout le processeur
MIN_SECONDS = 1
END_MARGIN = 0.5  # la fin peut dépasser un peu la durée annoncée par Medal (arrondi)


async def clips_channel(bot, guild: discord.Guild, fallback=None):
    """Le salon des clips choisi sur le site ; sinon `fallback` (/clip : le salon de la commande)."""
    channel_id = await bot.guild_settings.channel_for(guild.id, "clips")
    channel = guild.get_channel(channel_id) if channel_id else fallback
    if channel is None:
        raise ClipError("clip.no_channel")
    permissions = channel.permissions_for(guild.me)
    if not (permissions.send_messages and permissions.attach_files):
        raise ClipError("clip.cannot_post", channel=channel.mention)
    return channel


async def post_clip(bot, guild: discord.Guild, member: discord.Member, url: str, start, end,
                    title: str | None = None, fallback=None) -> discord.Message:
    """Vérifie tout, coupe, compresse et poste ; ClipError (expliquée au membre) sinon."""
    if not await bot.guild_settings.is_enabled(guild.id, "clips"):
        raise ClipError("clip.disabled")
    options = await bot.guild_settings.options(guild.id, "clips")
    channel = await clips_channel(bot, guild, fallback)
    start, end = parse_time(start), parse_time(end)
    seconds = end - start
    if seconds < MIN_SECONDS:
        raise ClipError("clip.end_before_start")
    if options["maxSeconds"] and seconds > options["maxSeconds"]:
        raise ClipError("clip.too_long", max=options["maxSeconds"])

    async with WORK:  # la limite du jour est vérifiée et notée dans le verrou : pas de double post
        if options["dailyLimit"] and await bot.database.clips_today(guild.id, member.id) >= options["dailyLimit"]:
            raise ClipError("clip.limit", count=options["dailyLimit"])
        clip = await asyncio.to_thread(resolve, url)
        if end > clip.duration + END_MARGIN:
            raise ClipError("clip.bad_range", duration=clock(clip.duration))

        path = await cut(clip.video, start, seconds, guild.filesize_limit)
        try:
            language = await bot.guild_settings.language(guild.id)
            name = escape_markdown((title or clip.title).strip()[:100]) or "Clip"
            text = t(language, "clip.posted", title=name, user=member.mention, seconds=round(seconds), url=clip.url)
            message = await channel.send(text, file=discord.File(path, "clip.mp4"),
                                         allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as error:
            print(f"⚠️ Clip non posté : {error}")
            raise ClipError("clip.failed") from None
        finally:
            os.remove(path)

        await bot.database.record_clip(guild.id, member.id, clip.url, message.id)
    return message
