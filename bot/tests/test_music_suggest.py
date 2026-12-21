"""Autocomplétion de /play : noms des choix, cache, et une seule recherche quand on tape vite."""
import asyncio
from types import SimpleNamespace

from cogs.music import suggest


def test_choice_name_keeps_the_duration_within_discord_limit():
    entry = {"title": "Kaaris - Zoo", "channel": "Kaaris", "duration": 327}
    assert suggest.choice_name(entry) == "Kaaris - Zoo — Kaaris (5:27)"
    long = suggest.choice_name({"title": "A" * 150, "uploader": "X", "duration": 4275})
    assert len(long) == 100 and long.endswith("… (1:11:15)")
    assert suggest.choice_name({"title": "Sans durée"}) == "Sans durée"


def test_fast_typing_searches_once_then_uses_the_cache(monkeypatch):
    searches = []

    def search(query):
        searches.append(query)
        return [(f"{query} — Kaaris (3:13)", "https://www.youtube.com/watch?v=m8LnqCSqNe4")]

    monkeypatch.setattr(suggest, "search", search)
    monkeypatch.setattr(suggest, "TYPING_PAUSE", 0.05)
    monkeypatch.setattr(suggest, "_cache", {})
    typing = SimpleNamespace(user=SimpleNamespace(id=1))

    async def scenario():
        # « kaa », « kaari », « kaaris » tapés d'affilée : seule la dernière saisie est cherchée
        first, second, last = await asyncio.gather(
            suggest.play_suggestions(typing, "kaa"), suggest.play_suggestions(typing, "kaari"),
            suggest.play_suggestions(typing, "kaaris"))
        assert first == second == [] and searches == ["kaaris"]
        assert last[0].value == "https://www.youtube.com/watch?v=m8LnqCSqNe4"

        again = await suggest.play_suggestions(typing, "  Kaaris ")
        assert again[0].name == last[0].name and searches == ["kaaris"]  # depuis le cache
        assert await suggest.play_suggestions(typing, "k") == []  # trop court
        assert await suggest.play_suggestions(typing, "https://youtu.be/x") == []  # déjà un lien
    asyncio.run(scenario())


def test_typing_fav_suggests_the_server_favorites():
    choices = asyncio.run(suggest.play_suggestions(SimpleNamespace(user=SimpleNamespace(id=1)), "fav"))
    assert [(choice.name, choice.value) for choice in choices] == [("❤️ Favoris du serveur", "favoris")]
