import asyncio

from services.guild_settings import GuildSettingsService


class FakeDatabase:
    def __init__(self, settings=None, options=None):
        self.settings = settings
        self.options = options or {}
        self.reads = 0

    async def get_guild_settings(self, guild_id):
        self.reads += 1
        return self.settings

    async def get_guild_options(self, guild_id):
        return self.options


def test_unconfigured_server_keeps_every_module():
    service = GuildSettingsService(FakeDatabase(settings=None))
    assert asyncio.run(service.is_enabled(1, "music"))
    assert asyncio.run(service.channel_for(1, "music")) is None


def test_configured_server_and_cache():
    db = FakeDatabase(settings={"modules": ["xp"], "channels": {"xp": 123}})
    service = GuildSettingsService(db)

    async def scenario():
        assert await service.is_enabled(1, "xp")
        assert not await service.is_enabled(1, "music")
        assert await service.channel_for(1, "xp") == 123

    asyncio.run(scenario())
    assert db.reads == 1


def test_options_merge_defaults():
    db = FakeDatabase(options={"xp": {"xpPerMessage": 20}})
    xp = asyncio.run(GuildSettingsService(db).options(1, "xp"))
    assert xp["xpPerMessage"] == 20
    assert xp["cooldownSeconds"] == 120  # valeur par défaut du catalogue


def test_options_are_reread_after_the_cache_delay(monkeypatch):
    """Sans notification du site (écoute coupée), un réglage changé est quand même pris en compte."""
    import services.guild_settings.service as module

    now = [1000.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: now[0])
    db = FakeDatabase(options={"gacha": {"claimCooldownMinutes": 120}})
    service = GuildSettingsService(db)

    async def cooldown():
        return (await service.options(1, "gacha"))["claimCooldownMinutes"]

    assert asyncio.run(cooldown()) == 120
    db.options = {"gacha": {"claimCooldownMinutes": 60}}
    now[0] += 10
    assert asyncio.run(cooldown()) == 120  # encore en cache
    now[0] += module.CACHE_SECONDS
    assert asyncio.run(cooldown()) == 60
