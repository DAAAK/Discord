import asyncio
from types import SimpleNamespace

import discord
from discord import app_commands

from core.tree import ModuleCommandTree, _expired


def _not_found(code: int) -> discord.NotFound:
    response = SimpleNamespace(status=404, reason="Not Found")
    return discord.NotFound(response, {"code": code, "message": "Unknown interaction"})


def test_expired_interaction_is_detected_even_wrapped():
    command = SimpleNamespace(name="play")
    assert _expired(_not_found(10062))
    assert _expired(app_commands.CommandInvokeError(command, _not_found(10062)))
    assert not _expired(_not_found(10008))  # autre « introuvable » : vraie erreur


def test_expired_interaction_does_not_try_to_answer():
    class Response:
        def is_done(self):
            return False

        async def send_message(self, *args, **kwargs):
            raise AssertionError("ne doit pas répondre à une interaction expirée")

    interaction = SimpleNamespace(command=SimpleNamespace(name="play"), response=Response())
    error = app_commands.CommandInvokeError(SimpleNamespace(name="play"), _not_found(10062))
    asyncio.run(ModuleCommandTree.on_error(None, interaction, error))
