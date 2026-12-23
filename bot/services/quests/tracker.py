"""Compter une action pour les quêtes : appelé par les jeux, le gacha, l'économie, les messages et le vocal.
Ne lève jamais d'erreur : une quête qui ne compte pas ne doit pas casser le jeu qui l'a appelée."""
from dataclasses import replace

from . import catalog
from .catalog import MODULES, Period, Quest, periods, pick, target
from .rewards import complete


async def current_quests(bot, guild_id: int) -> list[tuple[Period, list[Quest]]] | None:
    """[(jour, ses quêtes), (semaine, ses quêtes)], ou None si le module Quêtes est désactivé."""
    if not await bot.guild_settings.is_enabled(guild_id, "quests"):
        return None
    return [(period, await fixed_quests(bot, guild_id, period)) for period in periods()]


async def fixed_quests(bot, guild_id: int, period: Period) -> list[Quest]:
    """Les quêtes de la période, tirées une fois puis gardées en base (avec leur objectif) : modifier
    shared/quests.json ou activer un module ne change que les prochaines. Gardées aussi en mémoire."""
    cache = bot.__dict__.setdefault("quest_picks", {})
    if (guild_id, period.key) not in cache:
        enabled = {module for module in MODULES if await bot.guild_settings.is_enabled(guild_id, module)}
        drawn = [{"key": quest.key, "target": target(quest, period.scope)} for quest in pick(guild_id, period, enabled)]
        saved = await bot.database.fix_quest_picks(guild_id, period.key, drawn)
        by_key = {quest.key: quest for quest in catalog.QUESTS}
        goal = "daily" if period.scope == "daily" else "weekly"
        cache[guild_id, period.key] = [replace(by_key[item["key"]], **{goal: item["target"]})
                                       for item in saved if item["key"] in by_key]  # quête retirée du JSON : ignorée
        for old in [key for key in cache if key[1][0] == period.key[0] and key[1] < period.key]:
            del cache[old]  # périodes finies
    return cache[guild_id, period.key]


async def track(bot, guild_id: int | None, user_id: int, action: str, amount: int = 1, channel=None) -> None:
    """Avance les quêtes du jour et de la semaine du membre qui comptent cette `action` (ACTIONS), et donne
    la récompense (annoncée dans `channel`, ou le salon des quêtes) de celles qui sont finies."""
    if guild_id is None or amount <= 0:
        return
    try:
        for period, quests in await current_quests(bot, guild_id) or []:
            for quest in (quest for quest in quests if quest.action == action):
                if await bot.database.advance_quest(guild_id, user_id, period.key, quest.key, amount,
                                                    target(quest, period.scope)):
                    await complete(bot, guild_id, user_id, period, quest, quests, channel)
    except Exception as error:  # base indisponible, salon supprimé…
        print(f"⚠️ Quêtes : « {action} » non compté ({str(error)[:80]})")
