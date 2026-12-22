"""Écoute des changements faits sur le site (LISTEN/NOTIFY), rouverte si la connexion tombe."""
import asyncio
from typing import Callable

import asyncpg

# Canal PostgreSQL sur lequel le site d'administration annonce un changement.
NOTIFY_CHANNEL = "guild_settings_changed"
RETRY_SECONDS = 30


class SettingsListener:
    def __init__(self, database_url: str, on_guild: Callable[[int], None]):
        self.database_url = database_url
        self.on_guild = on_guild
        self.connection: asyncpg.Connection | None = None
        self.closing = False

    def _notified(self, _connection, _pid, _channel, payload: str) -> None:
        self.on_guild(int(payload))

    def _dropped(self, _connection) -> None:
        if not self.closing:
            print("⚠️ Écoute des réglages du site coupée, reconnexion…")
            asyncio.get_running_loop().create_task(self.start())

    async def start(self) -> None:
        while not self.closing:
            try:
                self.connection = await asyncpg.connect(self.database_url)
                await self.connection.add_listener(NOTIFY_CHANNEL, self._notified)
                self.connection.add_termination_listener(self._dropped)
                return
            except (OSError, asyncpg.PostgresError) as error:
                print(f"⚠️ Écoute des réglages du site impossible ({error}), nouvel essai dans {RETRY_SECONDS} s")
                await asyncio.sleep(RETRY_SECONDS)

    async def close(self) -> None:
        self.closing = True
        if self.connection is not None:
            await self.connection.close()
