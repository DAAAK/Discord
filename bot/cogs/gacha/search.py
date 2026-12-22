"""/chercher-carte recherche : une carte du gacha par nom ou anime (autocomplétion), avec son rang, sa rareté
et qui la possède sur le serveur. Cherche dans la copie du classement AniList (ranking.py)."""
import discord
from discord import app_commands

from services.i18n import t

from .anilist import Character
from .best import LAST_RANK, best_line, owner_text, rarity_at

LIMIT = 15


def character(row: dict) -> Character:
    return Character(row["characterid"], row["name"], row["anime"], row["image"], row["url"])


def card_embed(row: dict, owner: int | None, language: str) -> discord.Embed:
    """Une seule carte trouvée : grande image, rareté, rang et propriétaire."""
    rarity = rarity_at(row["rank"])
    lines = [t(language, "gacha.search_rank", emoji=rarity.emoji, rarity=rarity.name(language), rank=row["rank"])]
    if row["anime"]:
        lines.append(f"*{row['anime']}*")
    lines.append(owner_text(owner, language))
    embed = discord.Embed(title=row["name"], url=row["url"], description="\n".join(lines), color=rarity.color)
    if row["image"]:
        embed.set_image(url=row["image"])
    return embed


def search_embed(rows: list[dict], owners: dict[int, int], query: str, language: str) -> discord.Embed:
    exact = [row for row in rows if row["name"].casefold() == query.strip().casefold()]
    if len(rows) == 1 or len(exact) == 1:
        row = rows[0] if len(rows) == 1 else exact[0]
        return card_embed(row, owners.get(row["characterid"]), language)
    lines = [best_line(row["rank"], character(row), owners.get(row["characterid"]), language) for row in rows]
    embed = discord.Embed(title=t(language, "gacha.search_title", query=query), description="\n".join(lines),
                          color=rarity_at(rows[0]["rank"]).color)
    if rows[0]["image"]:
        embed.set_thumbnail(url=rows[0]["image"])
    embed.set_footer(text=t(language, "gacha.search_footer", count=len(rows)))
    return embed


class GachaSearchCommand:

    @app_commands.command(name="chercher-carte", description="Cherche une carte du gacha (nom ou anime) : son rang, sa rareté et qui l'a.")
    @app_commands.describe(recherche="Nom du perso ou de l'anime (ex. Gojo, One Piece).")
    @app_commands.guild_only()
    async def chercher_carte(self, interaction: discord.Interaction, recherche: app_commands.Range[str, 2, 80]) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        rows = await self.bot.database.search_ranking(recherche, LIMIT)
        if not rows:
            count = await self.bot.database.ranking_count()
            key = "gacha.search_loading" if count < LAST_RANK else "gacha.search_none"
            await interaction.response.send_message(t(language, key, query=recherche, count=count), ephemeral=True)
            return
        owners = await self.bot.database.gacha_owners(interaction.guild_id, [row["characterid"] for row in rows])
        await interaction.response.send_message(embed=search_embed(rows, owners, recherche, language))

    @chercher_carte.autocomplete("recherche")
    async def _complete_card(self, _interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        if len(current.strip()) < 2:
            return []
        rows = await self.bot.database.search_ranking(current, 25)
        return [app_commands.Choice(name=f"#{row['rank']} {row['name']}" + (f" — {row['anime']}" if row["anime"] else "")[:100],
                                    value=row["name"][:80])
                for row in rows]
