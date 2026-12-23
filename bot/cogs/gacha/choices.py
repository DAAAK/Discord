"""Autocomplétion des persos : ceux de sa propre collection, ou ceux du membre choisi."""
import discord
from discord import app_commands

from utils.options import option

from .rarity import BY_KEY


async def _choices(interaction: discord.Interaction, user_id: int, current: str) -> list[app_commands.Choice[str]]:
    cards = await interaction.client.database.search_gacha_cards(interaction.guild_id, user_id, current.strip())

    return [
        app_commands.Choice(
            name=f"{BY_KEY[card['rarity']].emoji} {card['name']} — {card['anime'] or '?'}"[:100],
            value=str(card["characterid"]),
        )
        for card in cards
    ]


async def own_cards(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    return await _choices(interaction, interaction.user.id, current)


async def member_cards(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Les persos du membre déjà choisi dans l'option `membre` (sinon : les siens)."""
    member = option(interaction, "membre")

    return await _choices(interaction, member.id if member else interaction.user.id, current)


async def resolve_card(database, guild_id: int, user_id: int, value: str) -> dict | None:
    """Le perso choisi dans la liste (valeur = ID AniList) ; texte tapé à la main : le premier
    perso de la collection dont le nom ou l'anime le contient."""
    if value.isdigit():
        return await database.get_gacha_card(guild_id, user_id, int(value))

    found = await database.search_gacha_cards(guild_id, user_id, value.strip(), 1)
    return found[0] if found else None
