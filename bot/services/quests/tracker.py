"""Compter une action pour les quêtes : appelé par les jeux, le gacha, l'économie, les messages et le vocal.
Ne lève jamais d'erreur : une quête qui ne compte pas ne doit pas casser le jeu qui l'a appelée."""
from .catalog import MODULES, Period, Quest, periods, pick, target
from .rewards import complete


async def current_quests(bot, guild_id: int) -> list[tuple[Period, list[Quest]]] | None:
    """[(jour, ses quêtes), (semaine, ses quêtes)], ou None si le module Quêtes est désactivé."""
    if not await bot.guild_settings.is_enabled(guild_id, "quests"):
        return None
    enabled = {module for module in MODULES if await bot.guild_settings.is_enabled(guild_id, module)}
    return [(period, pick(guild_id, period, enabled)) for period in periods()]


async def track(bot, guild_id: int | None, user_id: int, quest_key: str, amount: int = 1, channel=None) -> None:
    """Avance la quête `quest_key` du membre si elle fait partie des quêtes du jour ou de la semaine,
    et donne la récompense (annoncée dans `channel`, ou le salon des quêtes) quand elle est finie."""
    if guild_id is None or amount <= 0:
        return
    try:
        for period, quests in await current_quests(bot, guild_id) or []:
            quest = next((quest for quest in quests if quest.key == quest_key), None)
            if quest and await bot.database.advance_quest(guild_id, user_id, period.key, quest.key, amount,
                                                          target(quest, period.scope)):
                await complete(bot, guild_id, user_id, period, quest, quests, channel)
    except Exception as error:  # base indisponible, salon supprimé…
        print(f"⚠️ Quêtes : « {quest_key} » non compté ({str(error)[:80]})")
