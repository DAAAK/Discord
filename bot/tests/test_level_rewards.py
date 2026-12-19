import asyncio
from types import SimpleNamespace

import services.xp.rewards as rewards


class FakeRole(SimpleNamespace):
    def __hash__(self):
        return self.id


class FakeMember:
    def __init__(self, guild, roles):
        self.guild = guild
        self.roles = list(roles)

    async def add_roles(self, *roles, reason=None):
        self.roles += roles

    async def remove_roles(self, *roles, reason=None):
        self.roles = [r for r in self.roles if r not in roles]


class FakeSettings:
    def __init__(self, enabled=True, stack=True):
        self.enabled, self.stack = enabled, stack

    async def is_enabled(self, guild_id, module):
        return self.enabled

    async def options(self, guild_id, module):
        return {"stackRoles": self.stack}


class FakeDatabase:
    async def get_level_roles(self, guild_id):
        return [(5, 10), (10, 20), (20, 30)]


ROLES = {i: FakeRole(id=i) for i in (10, 20, 30)}
GUILD = SimpleNamespace(id=1, name="g", get_role=ROLES.get)


def run(member, level, settings):
    rewards._assignable = lambda role: True
    return asyncio.run(rewards.apply_level_roles(member, level, FakeDatabase(), settings))


def test_stacked_rewards():
    member = FakeMember(GUILD, [])
    added = run(member, 12, FakeSettings(stack=True))
    assert {r.id for r in added} == {10, 20}
    assert {r.id for r in member.roles} == {10, 20}


def test_only_highest_reward_without_stacking():
    member = FakeMember(GUILD, [ROLES[10]])
    run(member, 25, FakeSettings(stack=False))
    assert [r.id for r in member.roles] == [30]


def test_nothing_when_roles_module_disabled():
    member = FakeMember(GUILD, [])
    assert run(member, 50, FakeSettings(enabled=False)) == []
    assert member.roles == []
