import discord
from discord import app_commands

from services.i18n import t

from .rarity import BY_KEY, RARITIES

SHOWN = 20  # persos listés (les plus rares d'abord)


def collection_embed(member: discord.Member, cards: list[dict], language: str) -> discord.Embed:
    embed = discord.Embed(title=t(language, "gacha.collection_title", name=member.display_name), color=0xF5A524)
    embed.set_thumbnail(url=member.display_avatar.url)

    if not cards:
        embed.description = t(language, "gacha.collection_empty")
        return embed

    counts = {rarity.key: 0 for rarity in RARITIES}
    for card in cards:
        counts[card["rarity"]] = counts.get(card["rarity"], 0) + 1

    summary = " · ".join(f"{r.emoji} {r.name(language)} **{counts[r.key]}**" for r in RARITIES)
    lines = [
        f"{BY_KEY[card['rarity']].emoji} **{card['name']}** — {card['anime'] or '?'}"
        + (f" ×{card['copies']}" if card["copies"] > 1 else "")
        for card in cards[:SHOWN]
    ]
    if len(cards) > SHOWN:
        lines.append(t(language, "gacha.collection_more", count=len(cards) - SHOWN))

    embed.description = summary + "\n\n" + "\n".join(lines)
    embed.set_footer(text=t(language, "gacha.collection_footer", unique=len(cards),
                            rolls=sum(card["copies"] for card in cards)))
    return embed


class GachaCollectionCommand:

    @app_commands.command(name="collection", description="Affiche la collection de persos d'anime d'un membre.")
    @app_commands.describe(membre="Le membre dont tu veux voir la collection (toi par défaut)")
    async def collection(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        member = membre or interaction.user
        language = await self.bot.guild_settings.language(interaction.guild_id)
        cards = await self.bot.database.get_gacha_collection(interaction.guild_id, member.id)

        await interaction.response.send_message(embed=collection_embed(member, cards, language))
