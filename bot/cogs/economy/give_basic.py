"""Articles de base : rôle, boost et pack d'XP, tirage gacha garanti, bouclier, couleur, crime, admin."""
import discord

from cogs.gacha.rarity import roll_rarity_at_least
from services.i18n import t

from .context import Purchase
from .custom import EffectFailed, give_color


async def give_role(p: Purchase) -> str:
    role = p.member.guild.get_role(p.item["roleid"])
    try:
        await p.member.add_roles(role, reason=f"Boutique : {p.item['name']}")
    except discord.HTTPException as error:
        raise EffectFailed("economy.role_forbidden") from error
    hours = p.item["durationhours"]
    return t(p.language, "economy.bought_until", role=role.mention, hours=hours) if hours else ""


async def give_xp_boost(p: Purchase) -> str:
    until = await p.bot.database.add_xp_boost(p.guild_id, p.member.id, p.item["amount"], p.item["durationhours"])
    return t(p.language, "economy.boost_until", multiplier=f"×{p.item['amount'] / 100:g}",
             when=f"<t:{int(until.timestamp())}:R>")


async def give_xp(p: Purchase, amount: int) -> str:
    leveled_up, level, total = await p.bot.database.add_xp(p.guild_id, p.member.id, p.member.display_name, amount)
    if leveled_up:
        await p.bot.xp_service.send_level_up(p.member, level, total, p.interaction.channel)
    return t(p.language, "economy.xp_added", xp=amount)


async def give_gacha(p: Purchase) -> str:  # le perso tiré s'affiche dans sa propre carte
    if not await p.bot.get_cog("GachaCog").draw(p.interaction, roll_rarity_at_least(p.item["rarity"]), None, p.member):
        raise EffectFailed("economy.refunded")
    return ""


async def give_shield(p: Purchase) -> str:
    return t(p.language, "economy.shield_bought", count=await p.bot.database.add_streak_shield(p.guild_id, p.member.id))


async def give_color_role(p: Purchase) -> str:
    await give_color(p.bot, p.member, p.value)
    return t(p.language, "economy.color_done", color=f"#{p.value:06X}")


async def give_crime(p: Purchase) -> str:
    await p.bot.database.set_crime(p.guild_id, p.member.id, p.value)
    return t(p.language, "economy.crime_done", crime=p.value)


async def give_custom(p: Purchase) -> str:
    return t(p.language, "economy.bought_custom")


BASIC = {
    "role": give_role, "xp_boost": give_xp_boost, "xp_pack": lambda p: give_xp(p, p.item["amount"]),
    "gacha": give_gacha, "streak_shield": give_shield, "color": give_color_role, "crime": give_crime,
    "custom": give_custom,
}
