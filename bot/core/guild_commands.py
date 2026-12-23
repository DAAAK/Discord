"""Slash commands publiées serveur par serveur, dans la langue choisie sur le site (Admin > Général).

Les commandes du code servent de modèles (`bot.command_templates`) : pour chaque serveur, on en fait
des copies renommées d'après shared/commands.json (noms, descriptions, options, groupes).
"""
from copy import copy as shallow_copy

import discord
from discord import app_commands
from discord.ext import commands

from services.i18n.command_names import DATA


def templates(bot: commands.Bot) -> list:
    """Les commandes telles qu'écrites dans le code (le menu d'aide et le site les listent)."""
    return bot.__dict__.get("command_templates") or bot.tree.get_commands()


def _clone(command: app_commands.Command, key: str, entry: dict, language: str, parent) -> app_commands.Command:
    binding = command.binding  # le cog : la copie appelle la même fonction, avec le même self
    clone = command._copy_with(parent=parent, binding=binding, bindings={binding: binding}, set_on_binding=False)
    clone.name, clone.description = entry[language]
    clone._locale_name = clone._locale_description = None
    clone.extras = {**command.extras, "key": key}
    options = entry.get("options", {})
    for name, parameter in clone._params.items():
        parameter = clone._params[name] = shallow_copy(parameter)
        if name in options:
            display, parameter.description = options[name][language]
            parameter._rename = app_commands.locale_str(display)
        english = options.get(name, {}).get("choices", {}) if language == "en" else {}
        if isinstance(parameter.choices, list) and english:  # « 🪙 Pile » → « 🪙 Heads »
            parameter.choices = [app_commands.Choice(name=english.get(choice.name, choice.name), value=choice.value)
                                 for choice in parameter.choices]
    return clone


def build(commands_list: list, language: str) -> list:
    """Les commandes d'un serveur : celles du fichier renommées, regroupées si besoin ; les autres telles quelles."""
    result, groups = [], {}
    for command in commands_list:
        entry = DATA["commands"].get(command.name)
        if entry is None or isinstance(command, app_commands.Group):
            result.append(command)
            continue
        group_key = entry.get("group")
        if group_key is None:
            result.append(_clone(command, command.name, entry, language, None))
            continue
        group = groups.get(group_key)
        if group is None:
            name, description = DATA["groups"][group_key][language]
            group = groups[group_key] = app_commands.Group(name=name, description=description, guild_only=True)
            group.default_permissions = command.default_permissions
            result.append(group)
        elif group.default_permissions != command.default_permissions:
            group.default_permissions = None  # permissions différentes : visible par tous, vérifié à l'usage
        group.add_command(_clone(command, command.name, entry, language, group))
    return result


async def sync_guild(bot: commands.Bot, guild: discord.abc.Snowflake, publish: bool = True) -> None:
    """Remplace les commandes du serveur par celles de sa langue (et les publie sur Discord)."""
    language = await bot.guild_settings.language(guild.id)
    bot.tree.clear_commands(guild=guild)
    for command in build(templates(bot), language):
        bot.tree.add_command(command, guild=guild)
    bot.__dict__.setdefault("command_languages", {})[guild.id] = language
    if publish:
        try:
            await bot.tree.sync(guild=guild)
        except discord.HTTPException as error:
            print(f"⚠️ Commandes non publiées sur le serveur {guild.id} : {error}")


async def sync_if_language_changed(bot: commands.Bot, guild: discord.Guild) -> None:
    if bot.__dict__.get("command_languages", {}).get(guild.id) != await bot.guild_settings.language(guild.id):
        await sync_guild(bot, guild)
        print(f"🌐 {guild.name} : commandes republiées dans la nouvelle langue.")


async def publish_all(bot: commands.Bot) -> None:
    """Au démarrage : chaque serveur reçoit ses commandes (d'abord en mémoire pour répondre tout de suite)."""
    await bot.wait_until_ready()
    for guild in bot.guilds:
        await sync_guild(bot, guild, publish=False)
    for guild in bot.guilds:
        await sync_guild(bot, guild)
    print(f"✅ Slash commands publiées sur {len(bot.guilds)} serveur(s), dans la langue de chacun.")
