"""Lire une autre option pendant une autocomplétion, quelle que soit la langue du serveur."""
import discord
from discord import app_commands


def option(interaction: discord.Interaction, name: str):
    """`name` : le nom du paramètre dans le code (ex. membre). Sur Discord l'option peut s'appeler
    autrement (member sur un serveur en anglais, voir shared/commands.json)."""
    command = getattr(interaction, "command", None)
    parameter = command.get_parameter(name) if isinstance(command, app_commands.Command) else None
    return getattr(interaction.namespace, parameter.display_name if parameter else name, None)
