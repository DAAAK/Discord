import hmac

from aiohttp import web
from discord.ext import commands

import config
from bot_api import clips, gacha, gacha_best, health, music, previews, quests, resets
from bot_api.keys import BOT


@web.middleware
async def require_token(request: web.Request, handler):
    """Seul le site (qui connaît BOT_API_TOKEN) peut appeler cette API."""
    given = request.headers.get("Authorization", "")

    if not hmac.compare_digest(given.encode(), f"Bearer {config.BOT_API_TOKEN}".encode()):
        return web.json_response({"error": "Jeton invalide"}, status=401)

    try:
        return await handler(request)
    except web.HTTPException:
        raise
    except LookupError as error:  # serveur ou membre introuvable
        return web.json_response({"error": str(error)}, status=404)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)


def build_app(bot: commands.Bot) -> web.Application:
    app = web.Application(middlewares=[require_token])
    app[BOT] = bot
    app.add_routes([*health.routes, *previews.routes, *music.routes, *resets.routes, *clips.routes, *gacha.routes,
                    *gacha_best.routes, *quests.routes])

    return app


async def start_api(bot: commands.Bot) -> web.AppRunner | None:
    """Mini-API HTTP du bot, lue par le site (statut, aperçus, musiques, remises à zéro). Réseau privé Railway."""
    if not config.BOT_API_TOKEN:
        print("ℹ️ BOT_API_TOKEN absent : API interne désactivée (statut et aperçus indisponibles sur le site).")
        return None

    runner = web.AppRunner(build_app(bot), access_log=None)
    await runner.setup()
    # Toutes les interfaces, IPv4 et IPv6 (le réseau privé de Railway est en IPv6)
    await web.TCPSite(runner, host=None, port=config.BOT_API_PORT).start()
    print(f"🌐 API interne du bot sur le port {config.BOT_API_PORT}.")

    return runner
