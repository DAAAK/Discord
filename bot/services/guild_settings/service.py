import asyncio
import time
from typing import Awaitable, Callable

from database import Database
from services.guild_settings.listener import SettingsListener
from services.i18n import DEFAULT_LANGUAGE, LANGUAGES
from services.permissions import default_options

# Filet de sécurité : même sans notification (connexion d'écoute coupée), le cache se relit après ce délai.
CACHE_SECONDS = 60


class GuildSettingsService:
    """Lit / écrit la configuration des serveurs, avec un cache mémoire."""

    def __init__(self, database: Database):
        self.database = database
        self._cache: dict[int, dict | None] = {}
        self._options: dict[int, dict] = {}
        self._loaded: dict[int, float] = {}
        self._listener: SettingsListener | None = None

    def forget(self, guild_id: int) -> None:
        self._cache.pop(guild_id, None)
        self._options.pop(guild_id, None)

    def _expire(self, guild_id: int) -> None:
        if time.monotonic() - self._loaded.get(guild_id, 0) > CACHE_SECONDS:
            self.forget(guild_id)
            self._loaded[guild_id] = time.monotonic()

    async def listen(self, on_change: Callable[[int], Awaitable[None]]) -> None:
        """Recharge la config d'un serveur quand le site la modifie (LISTEN/NOTIFY)."""
        def changed(guild_id: int) -> None:
            self.forget(guild_id)
            asyncio.get_running_loop().create_task(on_change(guild_id))

        self._listener = SettingsListener(self.database.database_url, changed)
        await self._listener.start()

    async def close(self) -> None:
        if self._listener is not None:
            await self._listener.close()

    async def get(self, guild_id: int) -> dict | None:
        self._expire(guild_id)
        if guild_id not in self._cache:
            self._cache[guild_id] = await self.database.get_guild_settings(guild_id)

        return self._cache[guild_id]

    async def save(self, guild_id: int, modules: list[str], channels: dict[str, int]) -> None:
        await self.database.save_guild_settings(guild_id, modules, channels)

        self._cache[guild_id] = {"modules": modules, "channels": channels}

    async def is_enabled(self, guild_id: int, module_key: str) -> bool:
        settings = await self.get(guild_id)

        # Serveur pas encore configuré : tout reste actif (comportement d'origine).
        if settings is None:
            return True

        return module_key in settings["modules"]

    async def channel_for(self, guild_id: int, module_key: str) -> int | None:
        settings = await self.get(guild_id)

        if settings is None:
            return None

        return settings["channels"].get(module_key)

    async def _saved_options(self, guild_id: int) -> dict:
        self._expire(guild_id)
        if guild_id not in self._options:
            self._options[guild_id] = await self.database.get_guild_options(guild_id)

        return self._options[guild_id]

    async def language(self, guild_id: int | None) -> str:
        """Langue du serveur (fr / en), choisie sur le site."""
        if guild_id is None:
            return DEFAULT_LANGUAGE

        language = (await self._saved_options(guild_id)).get("general", {}).get("language")

        return language if language in LANGUAGES else DEFAULT_LANGUAGE

    async def options(self, guild_id: int, module_key: str) -> dict:
        """Réglages d'un module : valeurs par défaut (dans la langue du serveur) + celles du site."""
        saved = (await self._saved_options(guild_id)).get(module_key, {})

        return {**default_options(module_key, await self.language(guild_id)), **saved}
