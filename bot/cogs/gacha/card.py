import discord
from discord import app_commands

from services.i18n import t

from .choices import member_cards, resolve_card
from .rarity import BY_KEY


def owned_card_embed(card: dict, owner: discord.Member, language: str) -> discord.Embed:
    rarity = BY_KEY[card["rarity"]]
    embed = discord.Embed(
        title=f"{rarity.emoji} {card['name']}",
        url=f"https://anilist.co/character/{card['characterid']}",
        description=f"*{card['anime'] or t(language, 'gacha.unknown_anime')}*",
        color=rarity.color,
    )
    embed.add_field(name=t(language, "gacha.rarity"), value=f"{rarity.star_text}\n**{rarity.name(language)}**")
    embed.add_field(name=t(language, "gacha.popularity"),
                    value=t(language, "gacha.rank", rank=f"{card['popularityrank']:,}".replace(",", " ")))
    embed.add_field(name=t(language, "gacha.copies"), value=f"×{card['copies']}")
    embed.add_field(name="\u200b", value=t(language, "gacha.obtained", when=f"<t:{int(card['firstat'].timestamp())}:D>"),
                    inline=False)
    embed.set_footer(text=t(language, "gacha.owner", name=owner.display_name), icon_url=owner.display_avatar.url)

    if card["image"]:
        embed.set_image(url=card["image"])

    return embed


class GachaCardCommand:

    @app_commands.command(name="card", description="Affiche un perso d'une collection, avec son image.")
    @app_commands.describe(perso="Le perso à afficher", membre="À qui est la collection (toi par défaut)")
    @app_commands.autocomplete(perso=member_cards)
    async def card(self, interaction: discord.Interaction, perso: str, membre: discord.Member | None = None) -> None:
        owner = membre or interaction.user
        language = await self.bot.guild_settings.language(interaction.guild_id)
        card = await resolve_card(self.bot.database, interaction.guild_id, owner.id, perso)

        if not card:
            await interaction.response.send_message(t(language, "gacha.card_missing"), ephemeral=True)
            return

        await interaction.response.send_message(embed=owned_card_embed(card, owner, language))
