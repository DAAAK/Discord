import io
from datetime import datetime, time

import discord
from discord.ext import commands, tasks

import config
from utils.clock import PARIS

DM_LIMIT = 10 * 1024 * 1024  # taille maximale d'un fichier envoyé par un bot (hors serveur boosté)


class NightlyBackup:
    """Chaque nuit à 3 h (heure de Paris) : toutes les tables en CSV, dans un zip envoyé sur Discord."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def start(self) -> None:
        self.run.start()

    def stop(self) -> None:
        self.run.cancel()

    async def _destination(self) -> tuple[discord.abc.Messageable | None, int]:
        if config.BACKUP_CHANNEL_ID:
            channel = self.bot.get_channel(config.BACKUP_CHANNEL_ID)

            if isinstance(channel, discord.TextChannel):
                return channel, channel.guild.filesize_limit

            print(f"⚠️ BACKUP_CHANNEL_ID ({config.BACKUP_CHANNEL_ID}) : salon introuvable, envoi en privé.")

        return await self.bot.alerts.owner(), DM_LIMIT

    async def backup_now(self) -> str:
        data = await self.bot.database.dump_tables()
        destination, limit = await self._destination()
        name = f"sauvegarde-{datetime.now(PARIS):%Y-%m-%d}.zip"
        size = f"{len(data) / 1024:.0f} Ko"

        if destination is None:
            return "aucun destinataire"

        if len(data) > limit:
            await destination.send(f"⚠️ Sauvegarde trop lourde pour Discord ({size}) : utilise les backups Railway.")
            return f"trop lourde ({size})"

        await destination.send(f"🗄️ Sauvegarde de la base ({size}).", file=discord.File(io.BytesIO(data), filename=name))
        return f"envoyée ({size})"

    @tasks.loop(time=time(3, 0, tzinfo=PARIS))
    async def run(self) -> None:
        try:
            print(f"🗄️ Sauvegarde nocturne : {await self.backup_now()}.")
        except Exception as error:  # la sauvegarde ne doit jamais faire tomber le bot
            print(f"❌ Sauvegarde nocturne ratée : {error}")
            await self.bot.alerts.error("la sauvegarde nocturne", error)

    @run.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()
