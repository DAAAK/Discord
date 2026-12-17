import discord
from discord import app_commands


class AddGifMixin:

    # =====================================================
    # /ADD-GIF
    # =====================================================

    @app_commands.command(name="add-gif", description="Ajoute un GIF.")
    @app_commands.describe(name="Nom du GIF", url="URL du GIF")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_gif(
        self, interaction: discord.Interaction, name: str, url: str
    ) -> None:

        name = name.strip()
        url = url.strip()

        if not name:
            await interaction.response.send_message(
                "❌ Le nom ne peut pas être vide.", ephemeral=True
            )
            return

        if not (url.startswith("http://") or url.startswith("https://")):
            await interaction.response.send_message(
                "❌ L'URL doit commencer par " "`http://` ou `https://`.",
                ephemeral=True,
            )
            return

        added = await self.database.add_gif(name, url)

        if not added:
            await interaction.response.send_message(
                f"❌ Le GIF `{name}` existe déjà.", ephemeral=True
            )
            return

        await interaction.response.send_message(
            f"✅ GIF `{name}` ajouté.", ephemeral=True
        )
