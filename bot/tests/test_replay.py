"""Bouton Rejouer : relance la même commande pour celui qui clique, une seule fois."""
import asyncio
from types import SimpleNamespace

import discord
from discord import app_commands

from cogs.games.cog import GamesCog
from cogs.games.rps.views.replay import RPSReplayView


class FakeResponse:
    def __init__(self, log):
        self.log = log

    async def send_message(self, *args, **kwargs):
        self.log.append(("send", kwargs))


def interaction(user_id, log, message=None):
    async def original_response():
        return SimpleNamespace(id=len(log))
    return SimpleNamespace(
        user=SimpleNamespace(id=user_id, mention=f"<@{user_id}>", display_name=f"u{user_id}"),
        guild_id=1, channel_id=10, response=FakeResponse(log), original_response=original_response,
        message=message,
    )


def fake_bot():
    async def language(_guild_id):
        return "fr"
    return SimpleNamespace(guild_settings=SimpleNamespace(language=language))


def test_coinflip_replay_button_starts_a_new_flip_once():
    async def scenario():
        cog = GamesCog(fake_bot())
        log, edits = [], []

        await cog.coinflip.callback(cog, interaction(1, log))
        view = log[-1][1]["view"]
        assert view.children[0].label == "Rejouer"

        async def edit(**kwargs):
            edits.append(kwargs)
        finished = SimpleNamespace(edit=edit)

        await view._replay(interaction(2, log, finished))  # quelqu'un d'autre rejoue
        assert len([entry for entry in log if "embed" in entry[1]]) == 2
        assert edits == [{"view": None}]  # l'ancien bouton disparaît

        await view._replay(interaction(3, log, finished))  # deuxième clic : refusé
        assert log[-1][1].get("ephemeral") is True

    asyncio.run(scenario())


def test_rps_rematch_is_only_for_the_two_players():
    async def scenario():
        played = []

        class Cog:
            async def rps_vs_user(self, inter, choice, opponent, bet=None):
                played.append((inter.user.id, choice.value, opponent.id, bet))

        alice, bob = SimpleNamespace(id=1), SimpleNamespace(id=2)
        view = RPSReplayView(Cog(), "fr", players=(alice, bob), bet=50)
        log = []

        async def edit(**_):
            pass
        message = SimpleNamespace(edit=edit)

        await view._replay(interaction(3, log, message), app_commands.Choice(name="🪨 Pierre", value="rock"))
        assert played == [] and log[-1][1]["ephemeral"] is True  # spectateur : non

        await view._replay(interaction(2, log, message), app_commands.Choice(name="📄 Papier", value="paper"))
        assert played == [(2, "paper", 1, 50)]  # Bob défie Alice à son tour, avec la même mise

    asyncio.run(scenario())


def test_hangman_end_shows_the_replay_button():
    async def scenario():
        from cogs.games.hangman.logic.game import HangmanGame

        cog = GamesCog(fake_bot())
        edits = []

        async def edit(**kwargs):
            edits.append(kwargs)

        game = HangmanGame("AB", SimpleNamespace(id=1, mention="<@1>", display_name="u1"))
        game.message = SimpleNamespace(edit=edit)
        cog.active_hangman_games[10] = game
        message = SimpleNamespace(author=SimpleNamespace(mention="<@2>"), channel=SimpleNamespace(id=10),
                                  guild=SimpleNamespace(id=1))

        await cog.process_hangman_letter(message, game, "A")
        assert "view" not in edits[-1]  # partie pas finie : pas de bouton
        await cog.process_hangman_letter(message, game, "B")
        assert edits[-1]["view"].children[0].label == "Rejouer"  # gagné : bouton Rejouer
        assert 10 not in cog.active_hangman_games

    asyncio.run(scenario())
