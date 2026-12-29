"""Commun aux devinettes du salon (quiz perso, quiz emoji, anagramme) : le premier bon message gagne,
écrit exactement (quiz/fuzzy.py : ni faute de frappe, ni « à peu près »), puis XP et pièces
(montants réglés sur le site : onglet Économie pour les pièces, onglet XP pour l'XP)."""
import asyncio
from collections.abc import Awaitable

from services.economy import reward_game
from services.game_gain import game_gain_line
from services.i18n import t
from utils.collector import MessageCollector

from services.xp.games import reward_game_xp

from cogs.games.quiz.fuzzy import is_right


async def wait_answer(bot, channel_id: int, answers: set[str], seconds: float,
                      background: Awaitable | None = None):
    """(premier bon message ou None, secondes écoulées). `background` (image plus nette, indice…)
    tourne pendant l'écoute et s'arrête dès qu'on a un gagnant. Aucun message n'est perdu."""
    loop = asyncio.get_running_loop()
    start = loop.time()
    task = asyncio.ensure_future(background) if background is not None else None

    try:
        async with MessageCollector(bot, channel_id) as messages:
            while (candidate := await messages.next(start + seconds)) is not None:
                if is_right(candidate.content, answers):
                    return candidate, loop.time() - start
        return None, seconds
    finally:
        if task is not None:
            task.cancel()


async def reward_winner(bot, winner, language: str, key: str, xp_key: str, points: int = 1,
                        anime: str | None = None) -> str:
    """✅ sur le bon message, XP (réglage `xp_key` du module XP × `points`, plafonnée par jour)
    et pièces (réglage `key` de l'économie × `points`, + bonus Quiz du palier du gagnant si la réponse est d'un
    anime qu'il collectionne). Retourne la fin du message : « (+40 XP) 💰 +30 🪙 »."""
    await winner.add_reaction("✅")
    gained = await reward_game_xp(bot, winner.author, xp_key, winner.channel, points)
    percent = await quiz_bonus(bot, winner.author, anime)
    coins, economy = await reward_game(bot, winner.author, key, points, percent)
    text = t(language, "quiz.xp", xp=gained) if gained else ""
    won = await game_gain_line(bot, winner.author, language, coins, economy, key)
    if won and percent and coins:
        won += " " + t(language, "tiers.quiz_hit", percent=percent, anime=anime)
    return text + (" " + won if won else "")  # collé au message : toujours précédé d'une espace


async def quiz_bonus(bot, member, anime: str | None) -> int:
    """% de pièces en plus : palier du membre sur l'anime de la réponse (module Gacha actif)."""
    guild = getattr(member, "guild", None)
    if not anime or guild is None or not await bot.guild_settings.is_enabled(guild.id, "gacha"):
        return 0
    from cogs.gacha.tiers import anime_bonus  # import ici : le cog gacha charge beaucoup de choses
    return await anime_bonus(bot, guild.id, member.id, anime, "Quiz")


def hint(answer: str) -> str:
    """« One Piece » → « O _ _   P _ _ _ _ » : la première lettre de chaque mot et la longueur."""
    return "   ".join(" ".join([word[0]] + ["_"] * (len(word) - 1)) for word in answer.split())
