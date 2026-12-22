"""/quiz-emoji : animes variés et jamais deux fois la même suite d'emojis pour un anime."""
import asyncio
import os
import random
from collections import Counter

import pytest

from cogs.games.words.emoji_list import ANIMES, AVOID_SHARE, choose
from database import Database


def test_every_anime_has_several_unique_emoji_lines():
    every_line = Counter(line for anime in ANIMES for line in anime.emojis)
    assert len(ANIMES) >= 100
    assert all(len(anime.emojis) >= 2 for anime in ANIMES)
    assert [line for line, count in every_line.items() if count > 1] == []


def test_a_long_series_varies_animes_and_never_repeats_a_line_too_soon():
    rng, history = random.Random(7), []
    for _ in range(1500):
        anime, line = choose(history, rng)
        recent = []
        for title, _ in history:
            if title not in recent:
                recent.append(title)
        assert anime.title not in recent[: int(len(ANIMES) * AVOID_SHARE)]  # pas un des derniers animes
        shown = [old for title, old in history if title == anime.title]
        if len(shown) < len(anime.emojis):
            assert line not in shown  # toutes ses suites passent avant d'en revoir une
        else:
            assert line != shown[0]  # jamais la même que la fois d'avant
        history.insert(0, (anime.title, line))
        history = [h for i, h in enumerate(history) if h not in history[:i]]  # comme la table : une ligne par suite
    assert len({title for title, _ in history}) == len(ANIMES)  # tous les animes sont sortis


URL = os.getenv("TEST_DATABASE_URL")


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
def test_history_is_kept_per_server_most_recent_first():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM EmojiQuizHistory")
            await db.record_emoji_quiz(1, "Naruto", "🍥🦊🍜")
            await asyncio.sleep(0.01)
            await db.record_emoji_quiz(1, "One Piece", "👒🌊💎")
            await db.record_emoji_quiz(2, "Bleach", "🍓⚔️💀")
            await asyncio.sleep(0.01)
            await db.record_emoji_quiz(1, "Naruto", "🍥🦊🍜")  # ressortie : remonte en tête
            assert await db.emoji_quiz_history(1) == [("Naruto", "🍥🦊🍜"), ("One Piece", "👒🌊💎")]
            assert await db.emoji_quiz_history(2) == [("Bleach", "🍓⚔️💀")]
        finally:
            await db.disconnect()

    asyncio.run(scenario())
