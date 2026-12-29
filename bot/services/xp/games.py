"""XP gagnée dans les jeux (pendu, pierre-feuille-ciseaux, quiz, anagramme, blind test). Les montants et
le plafond par jour se règlent sur le site, onglet XP (réglages du module « xp »)."""
import discord

from services.gods import with_bonus
from services.i18n import t
from services.quests import track

# Quête avancée par chaque victoire (ou bonne réponse au blind test), même sans le module XP
QUEST_OF = {"rpsXp": "games", "hangmanXp": "games", "blindtestXp": "blindtest", "quizXpEasy": "quiz",
            "quizXpNormal": "quiz", "quizXpHard": "quiz", "emojiXp": "quiz", "anagramXp": "quiz", "spellXp": "quiz"}  # /draft : compté dans draft/ending.py (même avec mise)


async def reward_game_xp(bot, member: discord.Member, key: str, channel, count: float = 1) -> int:
    """Donne l'XP du réglage `key` (× `count`) sans dépasser le plafond du jour, annonce le passage
    de niveau dans `channel`. Retourne l'XP donnée (0 : module XP désactivé, montant 0 ou plafond atteint)."""
    guild = getattr(member, "guild", None)
    if guild is not None and key in QUEST_OF:
        await track(bot, guild.id, member.id, QUEST_OF[key], 1, channel)
    if guild is None or not await bot.guild_settings.is_enabled(guild.id, "xp"):
        return 0
    guild_id = guild.id

    options = await bot.guild_settings.options(guild_id, "xp")
    amount = await with_bonus(bot, guild_id, member.id, "xp", round(options[key] * count))  # Sadida (/dieu)
    if amount > 0:
        amount = await bot.database.cap_game_xp(guild_id, member.id, amount, options["gameXpDailyCap"])
    if amount <= 0:
        return 0

    leveled_up, level, total = await bot.database.add_xp(guild_id, member.id, member.display_name, amount)
    if leveled_up:
        await bot.xp_service.send_level_up(member, level, total, channel)
    return amount


def xp_text(language: str, xp: int) -> str:
    """« ✨ +20 XP » à ajouter sous un résultat, ou rien."""
    return t(language, "games.xp_gained", xp=xp) if xp else ""
