import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from cogs.general.help_message import FIELD_LIMIT, _chunks
from services.commands_catalog import list_commands


class XPCog(commands.Cog):  # même nom que le cog du module "xp"
    @app_commands.command(name="rank", description="Ton rang")
    async def rank(self, interaction: discord.Interaction) -> None: ...

    @app_commands.command(name="update-xp", description="Modifie l'XP")
    @app_commands.default_permissions(manage_guild=True)
    async def update_xp(self, interaction: discord.Interaction) -> None: ...


class GifsCog(commands.Cog):
    @app_commands.command(name="gif", description="Envoie un GIF")
    async def gif(self, interaction: discord.Interaction) -> None: ...


@app_commands.command(name="setup", description="Configure le bot")
@app_commands.default_permissions(manage_guild=True)
async def setup(interaction: discord.Interaction) -> None: ...


def _catalog():
    async def build():
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        await bot.add_cog(GifsCog())
        await bot.add_cog(XPCog())
        bot.tree.add_command(setup)
        return list_commands(bot.tree.get_commands())

    return asyncio.run(build())


def test_commands_are_read_from_the_code_with_their_module():
    catalog = {c.name: c for c in _catalog()}
    assert catalog["rank"].module == "xp" and not catalog["rank"].staff
    assert catalog["update-xp"].staff
    assert catalog["gif"].module == "gifs"
    assert catalog["setup"].module is None and catalog["setup"].staff


def test_commands_follow_module_order():
    # modules.json : xp avant gifs ; les commandes hors module en premier
    assert [c.name for c in _catalog()] == ["setup", "rank", "update-xp", "gif"]


def test_long_module_is_split_into_several_fields():
    lines = [f"`/commande-{i}` — " + "x" * 60 for i in range(40)]
    chunks = _chunks(lines)
    assert len(chunks) > 1
    assert all(len(chunk) <= FIELD_LIMIT for chunk in chunks)
    assert "\n".join(chunks).split("\n") == lines
