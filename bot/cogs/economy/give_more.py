"""Autres articles : coffre mystère, pack de tirages, boost de pièces, /daily doublé, badge, affiche dorée,
tours de /roue, « Double ou rien »."""
import random

from cogs.gacha.rarity import guild_chances, roll_rarity
from services.economy import coins
from services.i18n import t

from .context import Purchase
from .custom import EffectFailed
from .give_basic import give_shield, give_xp

# Coffre mystère : (chance en %, lot). Les pièces dépendent du prix du coffre.
LOOT = [(40, "coins"), (20, "xp"), (15, "gacha"), (10, "shield"), (10, "big"), (5, "jackpot")]


async def _coins(p: Purchase, amount: int, key: str) -> str:
    await p.bot.database.add_coins(p.guild_id, p.member.id, amount)
    return t(p.language, key, amount=coins(amount, p.options))


async def open_box(p: Purchase) -> str:
    price, enabled = p.item["price"], p.bot.guild_settings.is_enabled
    prize = random.choices([prize for _, prize in LOOT], weights=[chance for chance, _ in LOOT])[0]

    if prize == "xp" and await enabled(p.guild_id, "xp"):
        found = await give_xp(p, max(1, price // 2))
    elif prize == "gacha" and p.bot.get_cog("GachaCog") and await enabled(p.guild_id, "gacha") and \
            await p.bot.get_cog("GachaCog").draw(p.interaction, roll_rarity(await guild_chances(p.bot, p.guild_id)), None, p.member):
        found = t(p.language, "economy.box_gacha")
    elif prize == "shield":
        found = await give_shield(p)
    elif prize == "big":
        found = await _coins(p, price * random.randint(15, 20) // 10, "economy.box_coins")
    elif prize == "jackpot":
        found = await _coins(p, price * 5, "economy.box_jackpot")
    else:  # pièces (ou lot impossible ici : module désactivé, AniList en panne)
        found = await _coins(p, price * random.randint(3, 12) // 10, "economy.box_coins")
    return t(p.language, "economy.box_opened", prize=found)


async def give_pack(p: Purchase) -> str:
    count = p.item["amount"]
    failed = await p.bot.get_cog("GachaCog").draw_pack(p.interaction, count, p.member)
    if failed == count:
        raise EffectFailed("economy.refunded")
    if not failed:
        return ""
    refund = p.item["price"] * failed // count  # tirages ratés (AniList en panne) : rendus au payeur
    await p.bot.database.add_coins(p.guild_id, p.interaction.user.id, refund)
    return t(p.language, "economy.pack_refund", count=failed, amount=coins(refund, p.options))


async def give_coin_boost(p: Purchase) -> str:
    until = await p.bot.database.add_coin_boost(p.guild_id, p.member.id, p.item["amount"], p.item["durationhours"])
    return t(p.language, "economy.coin_boost_until", multiplier=f"×{p.item['amount'] / 100:g}",
             when=f"<t:{int(until.timestamp())}:R>")


async def give_double_daily(p: Purchase) -> str:
    total = await p.bot.database.add_double_dailies(p.guild_id, p.member.id, p.item["amount"])
    return t(p.language, "economy.double_daily_bought", count=total)


async def give_badge(p: Purchase) -> str:
    if not await p.bot.database.add_badge(p.guild_id, p.member.id, p.item["id"], p.item["emoji"], p.item["name"]):
        raise EffectFailed("economy.badge_owned")
    return t(p.language, "economy.badge_done", badge=f"{p.item['emoji']} {p.item['name']}")


async def give_gold_poster(p: Purchase) -> str:
    await p.bot.database.set_gold_poster(p.guild_id, p.member.id)
    return t(p.language, "economy.gold_done")


async def give_spins(p: Purchase) -> str:
    total = await p.bot.database.add_spins(p.guild_id, p.member.id, p.item["amount"])
    return t(p.language, "economy.spins_bought", count=total)


async def give_double_wins(p: Purchase) -> str:
    total = await p.bot.database.add_double_wins(p.guild_id, p.member.id, p.item["amount"])
    return t(p.language, "economy.double_wins_bought", count=total)


MORE = {
    "mystery_box": open_box, "gacha_pack": give_pack, "coin_boost": give_coin_boost,
    "daily_double": give_double_daily, "badge": give_badge, "golden_poster": give_gold_poster,
    "wheel_spin": give_spins, "double_win": give_double_wins,
}
