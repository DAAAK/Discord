import discord
from discord import app_commands

from cogs.general.slash.help_admin import admin_commands


def _tree() -> app_commands.CommandTree:
    tree = app_commands.CommandTree(discord.Client(intents=discord.Intents.none()))

    async def callback(interaction: discord.Interaction) -> None: ...

    for name, permissions in (("ban", {"ban_members": True}), ("setup", {"manage_guild": True}), ("rank", None)):
        command = app_commands.Command(name=name, description=name, callback=callback)
        if permissions:
            command.default_permissions = discord.Permissions(**permissions)
        tree.add_command(command)

    return tree


def _names(found: dict) -> set[str]:
    return {command.name for commands in found.values() for command in commands}


def test_admin_list_follows_the_member_permissions():
    tree = _tree()

    assert _names(admin_commands(tree, discord.Permissions.all())) == {"ban", "setup"}  # propriétaire
    assert _names(admin_commands(tree, discord.Permissions(administrator=True))) == {"ban", "setup"}
    assert _names(admin_commands(tree, discord.Permissions(ban_members=True))) == {"ban"}
    assert _names(admin_commands(tree, discord.Permissions.none())) == set()  # /rank n'est pas une commande admin
