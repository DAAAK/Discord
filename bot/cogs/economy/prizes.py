"""Lots de la roue (/roue) et des coffres sauvages : pièces, boost, perso gacha, bouclier, tour, Double ou rien."""
import random

import discord

from cogs.gacha.rarity import roll_rarity
from services.economy import coins
from services.i18n import t

BOOST = 200, 1  # boost de pièces gagné : ×2 pendant 1 h

# Cases de la roue, dans l'ordre où elles défilent : (emoji, lot, chances sur 100)
WHEEL = [
    ("🪙", "coins_small", 30), ("⚡", "boost", 10), ("💰", "coins", 25), ("🛡️", "shield", 8),
    ("💵", "coins_big", 12), ("🎴", "gacha", 8), ("🎲", "double", 5), ("💎", "jackpot", 2),
]
CHEST_ITEMS = ["shield", "spin", "double", "boost"]  # objet possible dans un coffre sauvage


def spin_wheel() -> int:
    """Index de la case gagnée."""
    return random.choices(range(len(WHEEL)), weights=[chance for *_, chance in WHEEL])[0]


def wheel_coins(prize: str, options: dict) -> int:
    """Pièces d'une case de la roue (0 : la case donne un objet)."""
    base = options["wheelCoins"]
    return {"coins_small": base // 2, "coins": base, "coins_big": base * 2, "jackpot": options["wheelJackpot"]}.get(prize, 0)


def wheel_labels(options: dict, language: str) -> list[list[str]]:
    """Texte de chaque case dessinée sur la roue : le montant (et la monnaie) ou le nom de l'objet."""
    labels = []
    for _, prize, _ in WHEEL:
        amount, named = wheel_coins(prize, options), prize not in ("coins_small", "coins", "coins_big")
        name = t(language, f"economy.wheel_label_{prize}") if named else options["currencyName"][:10]
        labels.append([f"{amount:,}".replace(",", " "), name] if amount else [name])
    return labels


def chest_coins(options: dict) -> int:
    """Pièces d'un coffre sauvage : de la moitié au double du montant réglé."""
    return options["chestCoins"] * random.randint(50, 200) // 100


def chest_item(options: dict) -> str | None:
    """Objet trouvé en plus des pièces (chance réglée sur le site), ou None."""
    return random.choice(CHEST_ITEMS) if random.randint(1, 100) <= options["chestItemChance"] else None


async def give_coins(bot, member: discord.Member, amount: int, options: dict, language: str) -> str:
    await bot.database.add_coins(member.guild.id, member.id, amount)
    return t(language, "economy.prize_coins", amount=coins(amount, options))


async def give_item(bot, interaction: discord.Interaction, member: discord.Member, prize: str,
                    language: str) -> str | None:
    """Donne un objet ; retourne sa ligne, ou None s'il ne peut pas être donné ici (perso sans gacha,
    AniList en panne) : l'appelant donne alors des pièces à la place."""
    guild_id, database = member.guild.id, bot.database
    if prize == "shield":
        return t(language, "economy.prize_shield", count=await database.add_streak_shield(guild_id, member.id))
    if prize == "spin":
        return t(language, "economy.prize_spin", count=await database.add_spins(guild_id, member.id, 1))
    if prize == "double":
        return t(language, "economy.prize_double", count=await database.add_double_wins(guild_id, member.id, 1))
    if prize == "boost":
        until = await database.add_coin_boost(guild_id, member.id, *BOOST)
        return t(language, "economy.prize_boost", when=f"<t:{int(until.timestamp())}:R>")
    gacha = bot.get_cog("GachaCog")
    if prize == "gacha" and gacha and await bot.guild_settings.is_enabled(guild_id, "gacha") \
            and await gacha.draw(interaction, roll_rarity(), None, member):
        return t(language, "economy.prize_gacha")
    return None
