"""Fenêtres de saisie avant l'achat d'une couleur de pseudo ou d'un crime pour l'affiche WANTED."""
import discord

from services.i18n import t

from .custom import CRIME_MAX, clean_crime, parse_color
from .purchase import buy_item


class PerkModal(discord.ui.Modal):

    def __init__(self, cog, item: dict, language: str):
        super().__init__(title=item["name"][:45])
        self.cog, self.item, self.language = cog, item, language
        color = item["kind"] == "color"
        self.answer = discord.ui.TextInput(
            label=t(language, "economy.color_label" if color else "economy.crime_label"),
            placeholder="#FF8800" if color else t(language, "economy.crime_placeholder"),
            min_length=6 if color else 2, max_length=7 if color else CRIME_MAX,
        )
        self.add_item(self.answer)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if self.item["kind"] == "color":
            value, error = parse_color(self.answer.value), "economy.color_invalid"
        else:
            value, error = clean_crime(self.answer.value), "economy.crime_invalid"

        if value is None:  # rien n'est payé
            await interaction.response.send_message(t(self.language, error), ephemeral=True)
            return
        await buy_item(self.cog, interaction, self.item["id"], value)
