"""Autocomplétion de /blindtest : playlists du serveur, et thèmes suggérés."""
import discord
from discord import app_commands

from .catalog import THEME_SUGGESTIONS

# Modes de jeu (option « mode ») : trouver le titre, ou la suite des paroles quand la musique se coupe
MODES = [
    app_commands.Choice(name="Trouver le titre", value="title"),
    app_commands.Choice(name="Trouver la suite des paroles", value="lyrics"),
]


async def playlist_choices(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    rows = await interaction.client.database.get_guild_playlists(interaction.guild_id)
    names = [row["name"] for row in rows if current.lower() in row["name"].lower()]
    return [app_commands.Choice(name=name, value=name) for name in names[:25]]


async def theme_choices(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Thèmes sûrs (catalogues Disney / anime) en premier, puis le texte tapé tel quel."""
    language = await interaction.client.guild_settings.language(interaction.guild_id)
    names = [name for name in THEME_SUGGESTIONS[language] if current.lower() in name.lower()]
    if current.strip() and current not in names:
        names.append(current.strip()[:100])
    return [app_commands.Choice(name=name, value=name) for name in names[:25]]
