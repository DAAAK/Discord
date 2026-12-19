import discord
from discord import app_commands

from ..autocomplete import GifAutocompleteMixin


class SendGifMixin:

    # =====================================================
    # /GIF
    # =====================================================

    @app_commands.command(name="gif", description="Envoie un GIF enregistré.")
    @app_commands.describe(name="Nom du GIF")
    @app_commands.autocomplete(name=GifAutocompleteMixin.gif_autocomplete)
    async def gif(self, interaction: discord.Interaction, name: str) -> None:

        gifs = await self.database.get_gifs(interaction.guild_id)

        gif = next(
            (
                (gif_name, url)
                for gif_name, url in gifs
                if gif_name.lower() == name.lower()
            ),
            None,
        )

        if gif is None:
            await interaction.response.send_message(
                f"❌ Le GIF `{name}` n'existe pas.", ephemeral=True
            )
            return

        _, url = gif

        await interaction.response.send_message(url)
