import asyncio
import os

import pytest

from discord import app_commands

from core import DiscordBot
from core.extensions import load_extensions
from services.i18n.commands import untranslated

URL = os.getenv("TEST_DATABASE_URL")


def _texts(command) -> list[str]:
    texts = [command.description]

    if isinstance(command, app_commands.Group):
        return texts + [text for sub in command.commands for text in _texts(sub)]

    for parameter in command.parameters:
        texts += [parameter.description, *(choice.name for choice in parameter.choices)]

    return texts


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini (certains cogs lisent la base au chargement)")
def test_every_command_text_has_an_english_translation():
    """Une commande ajoutée sans traduction : l'ajouter dans locales/commands.en.json."""

    async def scenario():
        bot = DiscordBot()
        bot.database.database_url = URL
        await bot.database.connect()
        await bot.database.prepare_schema(None)
        await load_extensions(bot)
        texts = [text for command in bot.tree.get_commands() for text in _texts(command) if text and text != "…"]
        await bot.close()
        return texts

    assert untranslated(asyncio.run(scenario())) == []
