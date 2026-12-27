"""Les Douze (module Krosmoz, /dieu) : chaque dieu donne un petit bonus dans les jeux du bot.
Les pourcentages se règlent sur le site (onglet Krosmoz, réglages godIop, godCra…)."""
from dataclasses import dataclass

from services.i18n import t


@dataclass(frozen=True)
class God:
    key: str
    emoji: str
    power: str  # ce que le dieu améliore (voir god_bonus)


GODS = (
    God("iop", "⚔️", "rps"),  # pièces du pierre-feuille-ciseaux (gain et mise gagnée contre le bot)
    God("cra", "🏹", "quiz"),  # pièces des quiz (perso, emoji, anagramme, devine le sort)
    God("feca", "🛡️", "cap"),  # plafond de pièces des jeux par jour
    God("osamodas", "🐉", "claim"),  # délai entre deux claims du gacha réduit
    God("enutrof", "💰", "wheel"),  # pièces gagnées à la roue (/roue)
    God("sram", "💀", "owner"),  # pièces quand quelqu'un tire un de tes persos du gacha
    God("xelor", "⏳", "time"),  # plus de temps aux quiz que tu lances
    God("ecaflip", "🎲", "casino"),  # bénéfice au casino, pile ou face et dés
    God("eniripsa", "💗", "daily"),  # pièces du /daily
    God("sadida", "🌿", "xp"),  # XP des jeux
    God("sacrieur", "🩸", "loss"),  # une partie de la mise perdue rendue
    God("pandawa", "🍶", "blindtest"),  # pièces du blind test
)
BY_KEY = {god.key: god for god in GODS}
# Gains des jeux (reward_game) améliorés par un dieu
GAME_POWERS = {"rpsWin": "rps", "blindtestPoint": "blindtest", "quizWin": "quiz", "emojiWin": "quiz",
               "anagramWin": "quiz", "spellWin": "quiz", "draftWin": "rps"}  # Iop : combats (chifoumi, draft)


def option_key(god_key: str) -> str:
    """Réglage du pourcentage d'un dieu : « godIop », « godCra »…"""
    return "god" + god_key.capitalize()


async def follower_god(bot, guild_id: int | None, user_id: int) -> God | None:
    """Le dieu du membre, ou None (pas de dieu, ou module Krosmoz désactivé)."""
    if guild_id is None or not await bot.guild_settings.is_enabled(guild_id, "krosmoz"):
        return None
    chosen = await bot.database.get_god(guild_id, user_id)
    return BY_KEY.get(chosen[0]) if chosen else None


async def god_bonus(bot, guild_id: int | None, user_id: int, power: str) -> int:
    """Pourcentage de bonus du membre pour `power` (0 s'il ne suit pas le dieu qui l'améliore)."""
    god = await follower_god(bot, guild_id, user_id)
    if god is None or god.power != power:
        return 0
    return max(0, (await bot.guild_settings.options(guild_id, "krosmoz")).get(option_key(god.key), 0))


async def with_bonus(bot, guild_id: int | None, user_id: int, power: str, amount: int) -> int:
    """`amount` augmenté du bonus du dieu du membre pour `power`."""
    return amount + amount * await god_bonus(bot, guild_id, user_id, power) // 100


def god_line(language: str, god_key: str, text: str) -> str:
    """« 🎲 Ecaflip : +12 🪙 » à ajouter sous un résultat."""
    return "\n" + t(language, "gods.bonus_line", emoji=BY_KEY[god_key].emoji,
                    god=t(language, f"gods.name_{god_key}"), text=text)
