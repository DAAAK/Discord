"""Quêtes du jour et de la semaine : périodes, tirage des quêtes, récompenses, bonus et base (JETABLE)."""
import asyncio
import os
from dataclasses import replace
from datetime import datetime
from zoneinfo import ZoneInfo
from types import SimpleNamespace

import pytest

from cogs.quests.command import bar
from database import Database
from services.quests import tracker
import json as jsonlib

from services.quests.catalog import ACTIONS, QUESTS_PATH, TIMEZONE, load, periods, pick, target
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
    assert all(quest.module is None for quest in pick(1, day, set()))  # sans module : messages et vocal seulement
    assert len({tuple(q.key for q in pick(g, day, ALL)) for g in range(20)}) > 1  # varient d'un serveur à l'autre
    assert all(len({q.action for q in pick(g, day, ALL)}) == 3 for g in range(50))  # jamais deux fois la même action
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
        self.picks = {}
        self.database = SimpleNamespace(advance_quest=self.advance, quest_progress=self.read, add_coins=self.add_coins,
                                        fix_quest_picks=self.fix_picks)

    async def fix_picks(self, _guild, period, picks):
        return self.picks.setdefault(period, picks)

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
            await tracker.track(bot, 1, 7, quest.action, target(quest, "daily"), channel)
            await tracker.track(bot, 1, 7, quest.action, 999, channel)  # déjà finie : plus rien
        return daily
    daily = asyncio.run(scenario())
    # 2e appel : 999 de plus, de quoi finir aussi les quêtes de la semaine qui comptent la même action
    weekly_done = sum(1 for quest in pick(1, week, ALL) if quest.action in {q.action for q in daily})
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
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM QuestPicks WHERE GuildId = 991")
            first = [{"key": "messages", "target": 30}]
            assert await db.fix_quest_picks(991, "d:2026-12-23", first) == first
            assert await db.fix_quest_picks(991, "d:2026-12-23", [{"key": "voice", "target": 9}]) == first  # gardé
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


def test_the_quests_json_is_valid_and_documents_every_action():
    raw = jsonlib.loads(QUESTS_PATH.read_text(encoding="utf-8"))
    assert set(raw["actions"]) == ACTIONS  # la liste d'aide du JSON = ce que le bot sait compter
    quests = load()
    assert len(quests) >= 6 and sum(q.daily > 0 for q in quests) >= 3 and sum(q.weekly > 0 for q in quests) >= 3
    assert all("{target}" in q.text["fr"] or q.daily <= 1 and q.weekly <= 1 for q in quests)


def test_a_mistake_in_the_json_is_reported_with_the_quest(tmp_path):
    def write(quests):
        path = tmp_path / "quests.json"
        path.write_text(jsonlib.dumps({"quests": quests}), encoding="utf-8")
        return path
    good = {"key": "a", "action": "messages", "daily": 5, "weekly": 0, "text": {"fr": "x", "en": "y"}}
    assert load(write([good]))[0].emoji == "🎯"  # emoji et module facultatifs
    for bad, message in (({**good, "action": "dormir"}, "action inconnue"), ({**good, "text": {"fr": "x"}}, "texte"),
                         ({**good, "daily": -1}, "négatifs")):
        with pytest.raises(ValueError, match=message):
            load(write([bad]))
    with pytest.raises(ValueError, match="double"):
        load(write([good, good]))


def test_two_quests_with_the_same_action_both_advance(monkeypatch):
    from services.quests.catalog import Quest
    small = Quest("msg_small", "messages", "💬", None, 2, 0, {"fr": "Envoie {target} messages", "en": "x"})
    big = Quest("msg_big", "messages", "💬", None, 5, 0, {"fr": "Envoie {target} messages", "en": "x"})
    monkeypatch.setattr(tracker, "pick", lambda _guild, period, _enabled: [small, big] if period.scope == "daily" else [])
    monkeypatch.setattr(tracker.catalog, "QUESTS", [small, big])
    bot = FakeBot()
    channel = Channel(bot)
    for _ in range(5):
        asyncio.run(tracker.track(bot, 1, 7, "messages", 1, channel))
    day = periods()[0].key
    assert bot.progress[(7, day, "msg_small")] == (2, True) and bot.progress[(7, day, "msg_big")] == (5, True)
    assert sum("Envoie 2 messages" in text for text in bot.sent) == 1 and sum("Envoie 5 messages" in text for text in bot.sent) == 1


def test_quests_of_a_period_never_change_even_if_the_json_changes(monkeypatch):
    bot = FakeBot()
    day = periods()[0]
    before = asyncio.run(tracker.current_quests(bot, 1))[0][1]
    first = before[0]
    # le JSON change en cours de journée : objectif modifié, autres quêtes ajoutées
    changed = [replace(quest, daily=quest.daily * 10) for quest in tracker.catalog.QUESTS]
    monkeypatch.setattr(tracker.catalog, "QUESTS", changed)
    monkeypatch.setattr(tracker, "pick", lambda *_: [changed[-1]])
    bot.quest_picks.clear()  # même après un redémarrage (mémoire vide), la base garde le tirage
    after = asyncio.run(tracker.current_quests(bot, 1))[0][1]
    assert [q.key for q in after] == [q.key for q in before]
    assert target(after[0], "daily") == target(first, "daily")  # l'objectif du tirage, pas le nouveau
    assert bot.picks[day.key][0] == {"key": first.key, "target": target(first, "daily")}
