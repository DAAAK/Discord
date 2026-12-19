import time
import traceback

import discord
from discord.ext import commands

ERROR_COOLDOWN = 600  # une même erreur n'est signalée qu'une fois toutes les 10 minutes


class OwnerAlerts:
    """Messages privés au propriétaire du bot : crash, redémarrages en boucle, erreurs."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.run_id: int | None = None
        self._last_sent: dict[str, float] = {}

    async def owner(self) -> discord.User | None:
        info = await self.bot.application_info()

        return info.team.owner if info.team and info.team.owner else info.owner

    async def send(self, content: str | None = None, **kwargs) -> bool:
        try:
            owner = await self.owner()

            if owner is None:
                return False

            await owner.send(content, **kwargs)
            return True
        except discord.HTTPException as error:
            print(f"⚠️ Alerte impossible à envoyer au propriétaire : {error}")
            return False

    async def error(self, where: str, error: BaseException) -> None:
        """Erreur inattendue : gardée pour le rapport de crash, et envoyée (sans spam) en privé."""
        details = "".join(traceback.format_exception(type(error), error, error.__traceback__))

        if self.run_id is not None:
            await self.bot.database.record_run_error(self.run_id, f"{where} : {details}")

        key = f"{where}:{type(error).__name__}:{error}"
        now = time.monotonic()

        if now - self._last_sent.get(key, -ERROR_COOLDOWN) < ERROR_COOLDOWN:
            return

        self._last_sent[key] = now
        await self.send(f"⚠️ **Erreur dans {where}**\n```py\n{details[-1700:]}\n```")
