import asyncio
from types import SimpleNamespace

from cogs.games.words import rounds
from services.game_gain import game_gain_text

OPTIONS = {"rpsWin": 15, "quizWin": 0, "currencyEmoji": "🪙"}


def test_same_cap_message_for_every_game():
    assert game_gain_text("fr", 15, OPTIONS, "rpsWin") == "💰 +15 🪙"
    assert game_gain_text("fr", 0, OPTIONS, "rpsWin") == "🔒 plafond de gains du jour atteint"
    assert game_gain_text("en", 0, OPTIONS, "rpsWin") == "🔒 daily game earnings cap reached"
    assert game_gain_text("fr", 0, OPTIONS, "quizWin") == ""  # le jeu ne rapporte rien : pas de plafond à dire
    assert game_gain_text("fr", 0, None, "rpsWin") == ""  # économie désactivée
    assert game_gain_text("fr", 15, OPTIONS, "rpsWin", 251) == "💰 +15 🪙 (solde : 251 🪙)"  # solde à jour


def test_word_games_show_the_cap_after_the_answer(monkeypatch):
    async def no_xp(*_args):
        return 0

    async def capped(*_args):
        return 0, {**OPTIONS, "anagramWin": 20}

    async def react(_emoji):
        pass

    monkeypatch.setattr(rounds, "reward_game_xp", no_xp)
    monkeypatch.setattr(rounds, "reward_game", capped)
    winner = SimpleNamespace(add_reaction=react, author=None, channel=None)
    text = asyncio.run(rounds.reward_winner(None, winner, "fr", "anagramWin", "anagramXp"))
    assert text == " 🔒 plafond de gains du jour atteint"
