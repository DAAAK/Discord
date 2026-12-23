"""Quêtes du jour et de la semaine : périodes, tirage des quêtes, récompenses, bonus et base (JETABLE)."""
import asyncio
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from types import SimpleNamespace

import pytest

from cogs.quests.command import bar
from database import Database
from services.quests import tracker
from services.quests.catalog import TIMEZONE, periods, pick, target
from services.xp import games

URL = os.getenv("TEST_DATABASE_URL")
ALL = {"games", "economy", "gacha"}


def test_periods_follow_paris_time_and_weeks_start_on_monday():
    day, week = periods(datetime(2026, 12, 23, 23, 30, tzinfo=TIMEZONE))  # un mercredi
    assert day.key == "d:2026-12-23" and day.ends == datetime(2026, 12, 24, tzinfo=TIMEZONE)
    assert week.key == "w:2026-W52" and week.ends == datetime(2026, 12, 28, tzinfo=TIMEZONE)
    assert periods(datetime(2026, 12, 23, 22, 30, tzinfo=ZoneInfo("UTC")))[0].key == "d:2026-12-23"  # 23 h 30 à Paris


def test_same_quests_for_the_whole_server_and_only_enabled_modules():
    day, week = periods(datetime(2026, 12, 23, 12, tzinfo=TIMEZONE))
    first = pick(1, day, ALL)
    assert first == pick(1, day, ALL) and len(first) == 3  # toujours les mêmes ce jour-là
    assert all(target(quest, "daily") > 0 for quest in first)
    assert {quest.key for quest in pick(1, day, set())} <= {"messages", "voice"}  # sans module : messages et vocal
    assert len({tuple(q.key for q in pick(g, day, ALL)) for g in range(20)}) > 1  # varient d'un serveur à l'autre
    assert all(target(quest, "weekly") > 0 for quest in pick(1, week, ALL))


def test_progress_bar():
    assert bar(0, 4) == "▱" * 8 and bar(2, 4) == "▰" * 4 + "▱" * 4 and bar(9, 4) == "▰" * 8


class FakeBot:
    """Le module Quêtes et l'économie actifs, pas le module XP ; avancée gardée en mémoire."""

    def __init__(self, modules=("quests", "economy", "games", "gacha")):
        self.progress, self.coins, self.sent = {}, {}, []
        self.modules = set(modules)
        options = {"quests": {"dailyCoins": 50, "dailyXp": 50, "weeklyCoins": 300, "weeklyXp": 250, "bonusCoins": 100},
                   "economy": {"currencyEmoji": "🪙"}}

        async def is_enabled(_guild, module):
            return module in self.modules

        async def get_options(_guild, module):
            return options[module]

        async def language(_guild):
            return "fr"

        async def channel_for(_guild, _module):
            return None
        self.guild_settings = SimpleNamespace(is_enabled=is_enabled, options=get_options, language=language,
                                              channel_for=channel_for)
        self.database = SimpleNamespace(advance_quest=self.advance, quest_progress=self.read, add_coins=self.add_coins)

    async def advance(self, _guild, user, period, quest, amount, goal):
        progress, done = self.progress.get((user, period, quest), (0, False))
        if done:
            return False
        progress = min(progress + amount, goal)
        self.progress[(user, period, quest)] = (progress, progress >= goal)
        return progress >= goal

    async def read(self, _guild, user, period_keys):
        return {(p, q): value for (u, p, q), value in self.progress.items() if u == user and p in period_keys}

    async def add_coins(self, _guild, user, amount):
        self.coins[user] = self.coins.get(user, 0) + amount

    def get_guild(self, _guild):
        return None


class Channel:
    def __init__(self, bot):
        self.bot = bot

    async def send(self, text, **_kwargs):
        self.bot.sent.append(text)


def test_finishing_quests_pays_each_once_and_the_daily_bonus_once():
    bot = FakeBot()
    channel = Channel(bot)
    day, week = periods()

    async def scenario():
        daily = pick(1, day, ALL)
        for quest in daily:
            await tracker.track(bot, 1, 7, quest.key, target(quest, "daily"), channel)
            await tracker.track(bot, 1, 7, quest.key, 999, channel)  # déjà finie : plus rien
        return daily
    daily = asyncio.run(scenario())
    # 2e appel : 999 de plus, de quoi finir aussi les quêtes de la semaine qui sont les mêmes
    weekly_done = sum(1 for quest in pick(1, week, ALL) if quest.key in {q.key for q in daily})
    assert bot.coins[7] == 3 * 50 + 100 + weekly_done * 300
    assert sum("terminé la quête du jour" in text for text in bot.sent) == 3
    assert sum("terminé la quête de la semaine" in text for text in bot.sent) == weekly_done
    assert sum("les 3 quêtes du jour : bonus **+100 🪙**" in text for text in bot.sent) == 1


def test_nothing_is_counted_when_the_module_is_off_or_the_quest_is_not_today():
    bot = FakeBot(modules=("economy",))
    asyncio.run(tracker.track(bot, 1, 7, "messages", 500, Channel(bot)))
    assert bot.progress == {} and bot.coins == {}
    bot = FakeBot()
    asyncio.run(tracker.track(bot, 1, 7, "quête-inconnue", 5, Channel(bot)))
    assert bot.progress == {}


def test_a_quiz_win_counts_even_without_the_xp_module(monkeypatch):
    seen = []

    async def fake_track(_bot, guild_id, user_id, quest, amount, _channel):
        seen.append((guild_id, user_id, quest, amount))
    monkeypatch.setattr(games, "track", fake_track)
    member = SimpleNamespace(guild=SimpleNamespace(id=1), id=7)
    bot = FakeBot(modules=("quests",))
    assert asyncio.run(games.reward_game_xp(bot, member, "quizXpHard", None, 3)) == 0
    assert asyncio.run(games.reward_game_xp(bot, member, "blindtestXp", None)) == 0
    assert seen == [(1, 7, "quiz", 1), (1, 7, "blindtest", 1)]


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
def test_quest_progress_in_the_database():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM QuestProgress WHERE GuildId = 991")
            assert not await db.advance_quest(991, 7, "d:2026-12-23", "messages", 20, 30)
            assert await db.quest_progress(991, 7, ["d:2026-12-23"]) == {("d:2026-12-23", "messages"): (20, False)}
            results = await asyncio.gather(*(db.advance_quest(991, 7, "d:2026-12-23", "messages", 10, 30) for _ in range(3)))
            assert results.count(True) == 1  # validée une seule fois, même en même temps
            assert await db.quest_progress(991, 7, ["d:2026-12-23"]) == {("d:2026-12-23", "messages"): (30, True)}
            assert await db.advance_quest(991, 7, "d:2026-12-23", "epic", 5, 1)  # d'un coup
            assert await db.quest_progress(991, 8, ["d:2026-12-23"]) == {}
            await db.prune_quests()
        finally:
            await db.disconnect()
    asyncio.run(scenario())


def test_bot_api_lists_the_quests_with_the_member_progress():
    import json

    from aiohttp.test_utils import make_mocked_request

    import bot_api.quests as route
    from bot_api.keys import BOT
    bot = FakeBot()
    day, _ = periods()
    first = pick(1, day, ALL)[0]
    bot.progress[(7, day.key, first.key)] = (1, False)
    body = json.loads(asyncio.run(route.quests(make_mocked_request("GET", "/quests?guild=1&user=7", app={BOT: bot}))).text)
    assert body["enabled"] and body["rewards"]["bonusCoins"] == 100
    daily = body["periods"][0]
    assert daily["scope"] == "daily" and len(daily["quests"]) == 3
    assert daily["quests"][0]["key"] == first.key and daily["quests"][0]["progress"] == 1
    assert daily["quests"][0]["label"]["fr"] and daily["quests"][0]["label"]["en"]
    bot.modules.discard("quests")
    off = json.loads(asyncio.run(route.quests(make_mocked_request("GET", "/quests?guild=1&user=7", app={BOT: bot}))).text)
    assert off == {"enabled": False, "rewards": None, "periods": []}
    with pytest.raises(ValueError):
        asyncio.run(route.quests(make_mocked_request("GET", "/quests?guild=1", app={BOT: bot})))
