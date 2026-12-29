import discord
from discord import app_commands

from utils.options import option

from .anime_pages import anime_embed, summary_embed
from .collection_card import collection_card
from .pages import CollectionView, collection_embed
from .tier_badges import anime_standing, collection_badges
from .trio import anime_info


async def anime_suggestions(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Les animes du membre choisi (toi par défaut), les plus fournis d'abord."""
    member = option(interaction, "membre") or interaction.user
    counts = await interaction.client.database.gacha_anime_counts(interaction.guild_id, member.id)
    typed = current.strip().lower()
    return [app_commands.Choice(name=f"{anime} ({count})"[:100], value=anime[:100])
            for anime, count in counts if typed in anime.lower()][:25]


class GachaCollectionCommand:

    @app_commands.command(name="collection", description="Affiche la collection de persos d'anime d'un membre.")
    @app_commands.describe(membre="Le membre dont tu veux voir la collection (toi par défaut)",
                           anime="Un seul anime : ses persos, le trio légendaire et qui a les autres")
    @app_commands.autocomplete(anime=anime_suggestions)
    async def collection(self, interaction: discord.Interaction, membre: discord.Member | None = None,
                         anime: str | None = None) -> None:
        member = membre or interaction.user
        language = await self.bot.guild_settings.language(interaction.guild_id)
        database = self.bot.database

        if anime:
            await interaction.response.defer()  # l'affiche et le trio peuvent venir d'AniList
            cards = await database.gacha_anime_cards(interaction.guild_id, anime.strip())
            title = cards[0]["anime"] if cards else anime.strip()
            info = await anime_info(self.bot, title, cards[0]["characterid"]) if cards else None
            standing = await anime_standing(self.bot, interaction.guild_id, member.id, title, language)
            embed = anime_embed(member, title, cards, info, language, standing)
            mine = [card for card in cards if card["userid"] == member.id]
            picture = await collection_card(title, standing.split(" · ")[0], (info or {}).get("cover"), mine) \
                if mine else None
            if picture:
                embed.set_image(url="attachment://collection.png")
            await interaction.followup.send(embed=embed, files=[picture] if picture else [],
                                            allowed_mentions=discord.AllowedMentions.none())
            return

        cards = await database.get_gacha_collection(interaction.guild_id, member.id)
        if not cards:
            await interaction.response.send_message(embed=collection_embed(member, cards, language))
            return

        counts = await database.gacha_anime_counts(interaction.guild_id, member.id)
        trios = await database.gacha_trios(interaction.guild_id, member.id)
        badges, titles = await collection_badges(self.bot, interaction.guild_id, member.id, counts, language)
        summary = summary_embed(member, counts, trios, language, badges, titles)  # 1re page : ses animes
        view = CollectionView(interaction.user.id, member, cards, language, summary)
        await interaction.response.send_message(embed=summary, view=view)
        view.message = await interaction.original_response()
