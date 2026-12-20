import asyncio
from types import SimpleNamespace

from cogs.blindtest import game as game_module
from cogs.blindtest.game import BlindtestGame

OPTIONS = {"blindtestPoint": 10, "currencyEmoji": "🪙"}


class Voice:
    def is_connected(self):
        return True

    async def disconnect(self, force):
        raise RuntimeError("déjà parti")  # ne doit pas empêcher les pièces ni les scores


def test_end_of_game_pays_and_shows_coins_even_if_voice_fails(monkeypatch):
    sent, paid = [], {}

    async def fake_reward(_bot, member, key, points):
        paid[member.id] = points
        return (0 if member.id == 2 else points * 10), OPTIONS  # joueur 2 : plafond du jour atteint

    async def send(embed=None, view=None, **_):
        sent.append(embed)

    monkeypatch.setattr(game_module, "reward_game", fake_reward)
    guild = SimpleNamespace(get_member=lambda user_id: SimpleNamespace(id=user_id))
    game = BlindtestGame(None, SimpleNamespace(guild=guild, send=send), Voice(), [], 0, "fr")
    game.scores = {1: 3, 2: 1}

    asyncio.run(game.run())

    assert paid == {1: 3, 2: 1}
    lines = sent[0].description.splitlines()
    assert "💰 +30 🪙" in lines[0] and "plafond" in lines[1]
    assert sent[0].footer.text == "10 🪙 par point marqué"
