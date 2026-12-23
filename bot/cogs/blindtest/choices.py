"""Autocomplétion de /blindtest : playlists du serveur, thèmes suggérés, et modes selon le thème."""
import discord
from discord import app_commands

from utils.options import option

from .catalog import THEME_SUGGESTIONS, title_only

# Modes de jeu (option « mode ») : trouver le titre, ou la suite des paroles quand la musique se coupe
MODES = {
    "fr": [("Trouver le titre", "title"), ("Trouver la suite des paroles", "lyrics")],
    "en": [("Find the title", "title"), ("Find the next lyrics", "lyrics")],
}


async def playlist_choices(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    rows = await interaction.client.database.get_guild_playlists(interaction.guild_id)
    names = [row["name"] for row in rows if current.lower() in row["name"].lower()]
    return [app_commands.Choice(name=name, value=name) for name in names[:25]]


async def mode_choices(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Rien à choisir pour les cartoons et Disney en français (seulement le titre) ; sinon les deux modes."""
    language = await interaction.client.guild_settings.language(interaction.guild_id)
    if title_only(option(interaction, "theme"), language):
        return []
    return [app_commands.Choice(name=name, value=value) for name, value in MODES[language]]


async def theme_choices(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Thèmes sûrs (catalogues Disney / anime) en premier, puis le texte tapé tel quel."""
    language = await interaction.client.guild_settings.language(interaction.guild_id)
    names = [name for name in THEME_SUGGESTIONS[language] if current.lower() in name.lower()]
    if current.strip() and current not in names:
        names.append(current.strip()[:100])
    return [app_commands.Choice(name=name, value=name) for name in names[:25]]
