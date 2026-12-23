"""/shop article:… : suggestions d'articles pendant la frappe, puis achat direct (sans réafficher la boutique)."""
import discord
from discord import app_commands

from services.economy import coins

from .effects import ASKS_INPUT
from .modals import PerkModal
from .purchase import buy_item


async def item_choices(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """« VIP — 500 🪙 » : les articles dont le nom contient le texte tapé (25 au plus, la limite de Discord)."""
    bot = interaction.client
    options = await bot.guild_settings.options(interaction.guild_id, "economy")
    items = await bot.database.get_shop_items(interaction.guild_id)
    typed = current.strip().lower()
    return [app_commands.Choice(name=f"{item['name']} — {coins(item['price'], options)}"[:100], value=str(item["id"]))
            for item in items if typed in item["name"].lower()][:25]


def find_item(items: list[dict], article: str) -> dict | None:
    """L'article choisi dans les suggestions (son id) ou tapé à la main (son nom, sans tenir compte des majuscules)."""
    text = article.strip()
    by_id = next((item for item in items if str(item["id"]) == text), None)
    return by_id or next((item for item in items if item["name"].strip().lower() == text.lower()), None)


async def pick_item(cog, interaction: discord.Interaction, item: dict, language: str,
                    recipient: discord.Member | None = None) -> None:
    """Couleur ou crime à écrire d'abord (payé à la validation du formulaire) ; sinon achat tout de suite."""
    if item["kind"] in ASKS_INPUT and recipient is None:
        await interaction.response.send_modal(PerkModal(cog, item, language))
        return
    await buy_item(cog, interaction, item["id"], recipient=recipient)
