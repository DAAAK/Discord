"""Ce qui tourne à côté des commandes : statut, sauvegarde, API interne, alertes."""
import asyncio
import signal
import sys
from datetime import datetime, timezone

from discord.ext import commands

from bot_api import start_api
from core.backup_task import NightlyBackup
from core.loop_monitor import watch_event_loop
from core.presence import LivePresence
from core.stale_commands import remove_stale_guild_commands
from services.alerts import startup_message


class AlertOnErrorMixin:
    """Erreur dans un événement Discord : traceback dans les logs + alerte au propriétaire."""

    async def on_error(self, event_method: str, *args, **kwargs) -> None:
        await super().on_error(event_method, *args, **kwargs)
        error = sys.exc_info()[1]

        if error is not None:
            await self.alerts.error(f"l'événement {event_method}", error)


async def start_background(bot: commands.Bot) -> None:
    bot.started_at = datetime.now(timezone.utc)
    bot.start_report = await bot.database.start_run()
    bot.alerts.run_id = bot.start_report.run_id

    bot.presence = LivePresence(bot)
    bot.backup = NightlyBackup(bot)
    bot.presence.start()
    bot.backup.start()
    bot.api_runner = await start_api(bot)

    bot.loop.create_task(watch_event_loop())
    bot.loop.create_task(remove_stale_guild_commands(bot))
    _close_on_sigterm(bot)


def _close_on_sigterm(bot: commands.Bot) -> None:
    """Railway arrête le bot avec SIGTERM (redéploiement) : arrêt propre, pas pris pour un crash."""
    try:
        bot.loop.add_signal_handler(signal.SIGTERM, lambda: asyncio.ensure_future(bot.close()))
    except (NotImplementedError, RuntimeError):  # Windows
        pass


async def announce_start(bot: commands.Bot) -> None:
    """Au premier on_ready : prévient le propriétaire si le démarrage précédent a mal fini."""
    report = getattr(bot, "start_report", None)
    bot.start_report = None

    message = startup_message(report) if report else None

    if message:
        await bot.alerts.send(message)


async def stop_background(bot: commands.Bot) -> None:
    for name in ("presence", "backup"):
        if hasattr(bot, name):
            getattr(bot, name).stop()

    if getattr(bot, "api_runner", None) is not None:
        await bot.api_runner.cleanup()
        bot.api_runner = None

    if bot.alerts.run_id is not None:
        await bot.database.stop_run(bot.alerts.run_id)
        bot.alerts.run_id = None
