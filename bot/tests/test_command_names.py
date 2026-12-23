"""Commandes publiées dans la langue du serveur : noms, groupes, options et appel de la vraie fonction."""
import asyncio
import json
from types import SimpleNamespace

import discord
import pytest
from discord import app_commands
from discord.ext import commands

from core.guild_commands import build
from services.i18n.command_names import command_name, load, slash
from utils.options import option


class EconomyCog(commands.Cog):
    def __init__(self):
        self.calls = []

    @app_commands.command(name="add-coins", description="Ajoute des pièces")
    @app_commands.default_permissions(manage_guild=True)
    async def add_coins(self, interaction: discord.Interaction, membre: discord.Member, montant: int) -> None:
        self.calls.append((membre, montant))

    @app_commands.command(name="remove-coins", description="Retire des pièces")
    @app_commands.default_permissions(manage_guild=True)
    async def remove_coins(self, interaction: discord.Interaction, membre: discord.Member, montant: int) -> None: ...

    @app_commands.command(name="coinflip", description="Pile ou face")
    @app_commands.choices(choix=[app_commands.Choice(name="🪙 Pile", value="pile")])
    async def coinflip(self, interaction: discord.Interaction, choix: str) -> None: ...


def _templates():
    async def make():
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        cog = EconomyCog()
        await bot.add_cog(cog)
        return cog, bot.tree.get_commands()
    return asyncio.run(make())


def test_names_follow_the_server_language():
    assert command_name("add-coins", "fr") == "pieces ajouter" and slash("add-coins", "en") == "/coins add"
    assert command_name("shop", "fr") == "boutique" and command_name("shop", "en") == "shop"
    assert command_name("inconnue", "en") == "inconnue"


def test_build_groups_renames_and_still_calls_the_code():
    cog, templates = _templates()
    english = {command.name: command for command in build(templates, "en")}
    assert set(english) == {"coins", "coinflip"}

    coins = english["coins"]
    assert isinstance(coins, app_commands.Group) and coins.default_permissions.manage_guild
    add = coins.get_command("add")
    assert [p.display_name for p in add.parameters] == ["member", "amount"]
    assert add.extras["key"] == "add-coins" and add.qualified_name == "coins add"
    assert english["coinflip"].parameters[0].choices[0].name == "🪙 Heads"
    assert templates[0].name == "add-coins"  # le modèle n'est pas modifié

    french = {command.name: command for command in build(templates, "fr")}
    assert [p.display_name for p in french["pieces"].get_command("ajouter").parameters] == ["membre", "montant"]

    asyncio.run(add._do_call(None, {"membre": "Alice", "montant": 5}))
    assert cog.calls == [("Alice", 5)]


def test_option_reads_the_renamed_option():
    _, templates = _templates()
    add = build(templates, "en")[0].get_command("add")
    interaction = SimpleNamespace(command=add, namespace=SimpleNamespace(member="Bob"))
    assert option(interaction, "membre") == "Bob"
    assert option(SimpleNamespace(namespace=SimpleNamespace(theme="rap")), "theme") == "rap"


def test_invalid_file_is_refused(tmp_path):
    path = tmp_path / "commands.json"
    good = {"groups": {}, "commands": {"shop": {"fr": ["boutique", "Achète"], "en": ["shop", "Buy"]}}}
    path.write_text(json.dumps(good), encoding="utf-8")
    assert load(path)["commands"]["shop"]["fr"][0] == "boutique"

    for broken, message in (
        ({"fr": ["Boutique Pas OK", "x"], "en": ["shop", "Buy"]}, "nom invalide"),
        ({"fr": ["boutique", ""], "en": ["shop", "Buy"]}, "description"),
        ({"group": "nope", "fr": ["boutique", "x"], "en": ["shop", "Buy"]}, "groupe inconnu"),
    ):
        path.write_text(json.dumps({"groups": {}, "commands": {"shop": broken}}), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            load(path)
