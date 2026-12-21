"""Poster un clip envoyé automatiquement par le programme du PC (tools/medal-watcher).

Le programme a déjà choisi et coupé le passage ; ici on vérifie le module et le salon, on
recompresse seulement si le fichier dépasse la limite d'envoi du serveur, puis on poste.
Pas de limite par jour : la clé d'envoi est personnelle et donnée par le propriétaire du bot.
"""
import os

import discord
from discord.utils import escape_markdown

from services.i18n import t

from .encode import cut
from .errors import ClipError
from .post import WORK, clips_channel

SOURCE = "medal:auto"  # ClipPosts.SourceUrl : pas de lien Medal, le clip vient du PC


def caption(language: str, member: discord.Member, seconds: float, title: str, game: str) -> str:
    """« 🎬 **Titre** • Jeu • clip de @membre (20 s) » ; sans titre Medal, le jeu sert de titre."""
    game = escape_markdown(game.strip()[:100])
    name = escape_markdown(title.strip()[:100]) or game or "Clip"
    if game and game != name:
        name = f"{name}** • **{game}"
    return t(language, "clip.auto_posted", title=name, user=member.mention, seconds=round(seconds))


async def post_upload(bot, guild: discord.Guild, member: discord.Member, path: str, size: int,
                      seconds: float, title: str = "", game: str = "") -> discord.Message:
    """`path` : la vidéo reçue (supprimée par l'appelant). ClipError si le serveur refuse."""
    if not await bot.guild_settings.is_enabled(guild.id, "clips"):
        raise ClipError("clip.disabled")
    channel = await clips_channel(bot, guild)

    async with WORK:
        video = path if size <= guild.filesize_limit else await cut(path, 0, seconds, guild.filesize_limit)
        try:
            language = await bot.guild_settings.language(guild.id)
            message = await channel.send(caption(language, member, seconds, title, game),
                                         file=discord.File(video, "clip.mp4"),
                                         allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as error:
            print(f"⚠️ Clip automatique non posté : {error}")
            raise ClipError("clip.failed") from None
        finally:
            if video != path:
                os.remove(video)

        await bot.database.record_clip(guild.id, member.id, SOURCE, message.id)
    return message
