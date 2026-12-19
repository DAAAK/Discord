"""Annonce d'un passage de niveau : message du serveur + carte image (style /profile)."""
from pathlib import Path

import discord

from database import Database
from services.guild_settings import GuildSettingsService
from services.i18n import t
from services.images.levelup_card import generate_levelup_card
from services.xp.rewards import apply_level_roles
from utils.templates import fill_template


async def announce_level_up(database: Database, guild_settings: GuildSettingsService, user: discord.abc.User,
                            level: int, xp: int, fallback_channel: discord.abc.Messageable | None = None,
                            bonus: str = "") -> None:
    """Annonce dans le salon choisi au /setup (sinon celui du message) + rôles de niveau."""
    if not isinstance(user, discord.Member):
        return

    guild = user.guild
    added = await apply_level_roles(user, level, database, guild_settings)

    channel_id = await guild_settings.channel_for(guild.id, "xp")
    channel = guild.get_channel(channel_id) if channel_id else fallback_channel

    if channel is None:
        return

    options = await guild_settings.options(guild.id, "xp")
    language = await guild_settings.language(guild.id)

    embed = discord.Embed(
        title=t(language, "levelup.title"),
        description=fill_template(options["levelUpMessage"], user, guild, level=level) + (f"\n{bonus}" if bonus else ""),
        color=discord.Color.gold(),
    )
    card = await _card(database, user, level, xp, added, language)

    if card is not None:
        embed.set_image(url="attachment://levelup.png")
    else:  # carte impossible : l'ancien affichage
        embed.set_thumbnail(url=user.display_avatar.url)
        if added:
            embed.add_field(name=t(language, "levelup.reward"), value=" ".join(role.mention for role in added))

    try:
        extra = {"file": discord.File(card, filename="levelup.png")} if card is not None else {}
        await channel.send(embed=embed, **extra)
    except discord.HTTPException as error:
        print(f"⚠️ Level up impossible à envoyer dans {channel}: {error}")
    finally:
        if card is not None:
            card.unlink(missing_ok=True)


async def _card(database: Database, user: discord.Member, level: int, xp: int, added: list,
                language: str) -> Path | None:
    """Carte image du passage de niveau, ou None si elle n'a pas pu être faite."""
    _, current_xp, next_level_xp, _ = database.get_xp_stats(xp, level)

    try:
        return await generate_levelup_card(user, user.display_name, level, current_xp, next_level_xp,
                                           [role.name for role in added], language)
    except Exception as error:
        print(f"⚠️ Carte de level up impossible pour {user}: {error}")
        return None
