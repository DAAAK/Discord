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
