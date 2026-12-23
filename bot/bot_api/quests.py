"""Quêtes du jour et de la semaine pour le site (page « Infos du serveur »).

GET /quests?guild=…&user=… → {enabled, rewards, periods: [{scope, endsAt, quests: [{key, emoji, target, label, progress, done}]}]}
`label` : {fr, en}. `progress` / `done` : l'avancée du membre `user`.
"""
from aiohttp import web

from bot_api.keys import BOT
from services.i18n import t
from services.quests import current_quests
from services.quests.catalog import target

routes = web.RouteTableDef()


@routes.get("/quests")
async def quests(request: web.Request) -> web.Response:
    bot = request.app[BOT]
    try:
        guild_id, user_id = int(request.query["guild"]), int(request.query["user"])
    except (KeyError, ValueError):
        raise ValueError("Paramètres guild et user attendus") from None
    current = await current_quests(bot, guild_id)
    if not current:
        return web.json_response({"enabled": False, "rewards": None, "periods": []})
    progress = await bot.database.quest_progress(guild_id, user_id, [period.key for period, _ in current])
    periods = []
    for period, items in current:
        rows = []
        for quest in items:
            goal = target(quest, period.scope)
            done_count, done = progress.get((period.key, quest.key), (0, False))
            rows.append({"key": quest.key, "emoji": quest.emoji, "target": goal, "progress": done_count, "done": done,
                         "label": {language: t(language, f"quests.q_{quest.key}", target=goal) for language in ("fr", "en")}})
        periods.append({"scope": period.scope, "endsAt": period.ends.isoformat(), "quests": rows})
    rewards = await bot.guild_settings.options(guild_id, "quests")
    return web.json_response({"enabled": True, "rewards": rewards, "periods": periods})
