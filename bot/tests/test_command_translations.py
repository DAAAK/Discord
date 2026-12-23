import asyncio
import os

import pytest

from discord import app_commands

from core import DiscordBot
from core.extensions import load_extensions
from core.guild_commands import build
from services.i18n.command_names import DATA

URL = os.getenv("TEST_DATABASE_URL")


async def _commands() -> list:
    bot = DiscordBot()
    bot.database.database_url = URL
    await bot.database.connect()
    await bot.database.prepare_schema(None)
    await load_extensions(bot)
    commands = bot.tree.get_commands()
    await bot.close()
    return commands


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini (certains cogs lisent la base au chargement)")
def test_every_command_and_option_is_in_commands_json():
    """Une commande ou une option ajoutée sans nom ni description : l'ajouter dans shared/commands.json."""
    commands = asyncio.run(_commands())

    assert {command.name for command in commands} == set(DATA["commands"])
    for command in commands:
        options = DATA["commands"][command.name].get("options", {})
        assert set(options) == {parameter.name for parameter in command.parameters}, command.name
        for parameter in command.parameters:  # choix des menus : traduits dans "choices" de l'option
            assert set(options[parameter.name].get("choices", {})) == {c.name for c in parameter.choices}, \
                f"{command.name} > {parameter.name}"

    for language in ("fr", "en"):
        published = build(commands, language)
        names = [command.name for command in published]
        assert len(names) == len(set(names)) <= 100, f"noms en double ou plus de 100 commandes ({language})"
        for group in (command for command in published if isinstance(command, app_commands.Group)):
            children = [child.name for child in group.commands]
            assert len(children) == len(set(children)) <= 25, f"/{group.name} ({language})"
        for command in (c for c in published if isinstance(c, app_commands.Command)):
            displayed = [parameter.display_name for parameter in command.parameters]
            assert len(displayed) == len(set(displayed)), f"/{command.name} ({language})"
