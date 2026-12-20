from aiohttp import web

from bot_api.keys import BOT
from services.resets import RESETS

routes = web.RouteTableDef()


@routes.post("/reset/{kind}")
async def reset(request: web.Request) -> web.Response:
    """Remise à zéro demandée par le site (qui a déjà vérifié que c'est le propriétaire du serveur).
    Corps : {"guild": "…", "user": "…" (absent : tout le serveur)}. Réponse : {"count": membres concernés}."""
    reset_now = RESETS.get(request.match_info["kind"])
    body = await request.json() if request.can_read_body else {}

    try:
        guild_id = int(body["guild"])
        user_id = int(body["user"]) if body.get("user") else None
    except (KeyError, TypeError, ValueError):
        raise ValueError("Paramètres guild (et user) attendus") from None
    if reset_now is None:
        raise ValueError("Remise à zéro inconnue")

    guild = request.app[BOT].get_guild(guild_id)
    if guild is None:
        raise LookupError("Le bot n'est pas sur ce serveur")
    return web.json_response({"count": await reset_now(request.app[BOT], guild, user_id)})
