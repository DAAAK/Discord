import math
import os
from datetime import datetime, timezone

from aiohttp import web

from bot_api.keys import BOT

routes = web.RouteTableDef()


def status(bot) -> dict:
    started = getattr(bot, "started_at", None)
    latency = bot.latency

    return {
        "online": bot.is_ready() and not bot.is_closed(),
        "latencyMs": round(latency * 1000) if math.isfinite(latency) else None,
        "startedAt": started.isoformat() if started else None,
        "uptimeSeconds": int((datetime.now(timezone.utc) - started).total_seconds()) if started else 0,
        "guilds": len(bot.guilds),
        "members": sum(guild.member_count or 0 for guild in bot.guilds),
        "voiceConnections": len(bot.voice_clients),
        # Railway renseigne le commit déployé
        "version": (os.getenv("RAILWAY_GIT_COMMIT_SHA") or "")[:7] or None,
    }


@routes.get("/health")
async def health(request: web.Request) -> web.Response:
    return web.json_response(status(request.app[BOT]))
