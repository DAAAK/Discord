from datetime import datetime, timezone

import discord

# Bans faits par le bot (/ban) : déjà journalisés avec le modérateur, l'événement Discord est ignoré.
_bans_by_bot: set[tuple[int, int]] = set()


def remember_bot_ban(guild_id: int, user_id: int) -> None:
    _bans_by_bot.add((guild_id, user_id))


def was_banned_by_bot(guild_id: int, user_id: int) -> bool:
    try:
        _bans_by_bot.remove((guild_id, user_id))
        return True
    except KeyError:
        return False


def log_embed(title: str, color: discord.Color, **fields: str) -> discord.Embed:
    embed = discord.Embed(title=title, color=color, timestamp=datetime.now(timezone.utc))

    for name, value in fields.items():
        embed.add_field(name=name.replace("_", " ").capitalize(), value=str(value)[:1024] or "—", inline=False)

    return embed


async def send_log(bot, guild: discord.Guild, embed: discord.Embed) -> None:
    """Envoie dans le salon des logs choisi au /setup, si le module Logs est actif."""
    settings = bot.guild_settings

    if not await settings.is_enabled(guild.id, "logs"):
        return

    channel_id = await settings.channel_for(guild.id, "logs")
    channel = guild.get_channel(channel_id) if channel_id else None

    if not isinstance(channel, discord.TextChannel):
        return

    try:
        await channel.send(embed=embed)
    except discord.HTTPException as error:
        print(f"⚠️ Log impossible sur {guild.name}: {error}")
