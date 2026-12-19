import discord
from discord import app_commands

from .pages import PAGE_SIZE, CollectionView, collection_embed


class GachaCollectionCommand:

    @app_commands.command(name="collection", description="Affiche la collection de persos d'anime d'un membre.")
    @app_commands.describe(membre="Le membre dont tu veux voir la collection (toi par défaut)")
    async def collection(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        member = membre or interaction.user
        language = await self.bot.guild_settings.language(interaction.guild_id)
        cards = await self.bot.database.get_gacha_collection(interaction.guild_id, member.id)
        embed = collection_embed(member, cards, language)

        if len(cards) <= PAGE_SIZE:
            await interaction.response.send_message(embed=embed)
            return

        view = CollectionView(interaction.user.id, member, cards, language)
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()
