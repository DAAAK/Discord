import discord
from discord import app_commands

from ..autocomplete import GifAutocompleteMixin


class EditGifMixin:

    # =====================================================
    # /UPDATE-GIF
    # =====================================================

    @app_commands.command(name="update-gif", description="Modifie un GIF.")
    @app_commands.describe(name="Nom du GIF", url="Nouvelle URL")
    @app_commands.autocomplete(name=GifAutocompleteMixin.gif_autocomplete)
    @app_commands.checks.has_permissions(administrator=True)
    async def update_gif(
        self, interaction: discord.Interaction, name: str, url: str
    ) -> None:

        url = url.strip()

        if not (url.startswith("http://") or url.startswith("https://")):
            await interaction.response.send_message("❌ URL invalide.", ephemeral=True)
            return

        updated = await self.database.update_gif(name, url)

        if not updated:
            await interaction.response.send_message(
                f"❌ Le GIF `{name}` n'existe pas.", ephemeral=True
            )
            return

        await interaction.response.send_message(
            f"✅ GIF `{name}` modifié.", ephemeral=True
        )

    # =====================================================
    # /DELETE-GIF
    # =====================================================

    @app_commands.command(name="delete-gif", description="Supprime un GIF.")
    @app_commands.describe(name="Nom du GIF à supprimer")
    @app_commands.autocomplete(name=GifAutocompleteMixin.gif_autocomplete)
    @app_commands.checks.has_permissions(administrator=True)
    async def delete_gif(self, interaction: discord.Interaction, name: str) -> None:

        deleted = await self.database.delete_gif(name)

        if not deleted:
            await interaction.response.send_message(
                f"❌ Le GIF `{name}` n'existe pas.", ephemeral=True
            )
            return

        await interaction.response.send_message(
            f"🗑️ GIF `{name}` supprimé.", ephemeral=True
        )
