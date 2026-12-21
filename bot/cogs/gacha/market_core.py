"""Marché du gacha : l'annonce d'une vente (avec son bouton « Acheter » qui n'expire jamais) et l'achat,
le même pour le bouton, /marche et le site. Les pièces vont au vendeur, le perso à l'acheteur."""
import re

import discord

from services.economy import coins, economy_options
from services.i18n import t

from .rarity import BY_KEY
from .trio import safe_check_trios

NO_PING = discord.AllowedMentions.none()
BUY_ID = "gacha:buy:{character}:{price}"


def sale_embed(card: dict, price: int, seller_id: int, economy: dict, language: str) -> discord.Embed:
    rarity = BY_KEY[card["rarity"]]
    embed = discord.Embed(title=f"🏷️ {rarity.emoji} {card['name']}", color=rarity.color,
                          description=t(language, "market.sale", anime=card["anime"] or "?",
                                        rarity=rarity.name(language), price=coins(price, economy),
                                        seller=f"<@{seller_id}>"))
    if card.get("image"):
        embed.set_thumbnail(url=card["image"])
    return embed


async def buy(bot, guild: discord.Guild, buyer: discord.Member, character_id: int, expected_price: int | None,
              channel=None) -> tuple[bool, str]:
    """(réussi, message pour l'acheteur). Réussi : annonce dans `channel` (s'il y en a un) et trio vérifié."""
    language = await bot.guild_settings.language(guild.id)
    economy = await economy_options(bot, guild.id)
    if economy is None:
        return False, t(language, "economy.disabled")

    result = await bot.database.buy_gacha_card(guild.id, buyer.id, character_id, expected_price)
    status = result["status"]
    if status == "price":
        return False, t(language, "market.price_changed", price=coins(result["price"], economy))
    if status == "poor":
        balance = await bot.database.get_balance(guild.id, buyer.id)
        return False, t(language, "economy.not_enough", balance=coins(balance, economy))
    if status != "ok":
        return False, t(language, f"market.{status}")

    card, seller = result["card"], result["seller"]
    text = t(language, "market.bought", buyer=buyer.mention, emoji=BY_KEY[card["rarity"]].emoji, name=card["name"],
             seller=f"<@{seller}>", price=coins(result["price"], economy))
    if channel is not None:
        try:
            await channel.send(text, allowed_mentions=discord.AllowedMentions(users=[discord.Object(seller)]))
        except discord.HTTPException:
            pass  # l'achat est fait, seule l'annonce manque
        await safe_check_trios(bot, buyer, channel)
    return True, text


class BuyButton(discord.ui.DynamicItem[discord.ui.Button], template=r"gacha:buy:(?P<character>\d+):(?P<price>\d+)"):
    """Sous l'annonce d'une vente. Le prix est dans le bouton : si le vendeur l'a changé depuis, refus."""

    def __init__(self, character_id: int, price: int, label: str = "Acheter"):
        super().__init__(discord.ui.Button(label=label, emoji="🛒", style=discord.ButtonStyle.success,
                                           custom_id=BUY_ID.format(character=character_id, price=price)))
        self.character_id, self.price = character_id, price

    @classmethod
    async def from_custom_id(cls, interaction, item, match: re.Match[str]):
        return cls(int(match["character"]), int(match["price"]))

    @classmethod
    def view(cls, character_id: int, price: int) -> discord.ui.View:
        view = discord.ui.View(timeout=None)
        view.add_item(cls(character_id, price))
        return view

    async def callback(self, interaction: discord.Interaction) -> None:
        ok, text = await buy(interaction.client, interaction.guild, interaction.user, self.character_id, self.price)
        if not ok:
            await interaction.response.send_message(text, ephemeral=True)
            return
        embed = interaction.message.embeds[0] if interaction.message and interaction.message.embeds else None
        if embed is not None:
            embed.add_field(name="✅", value=text, inline=False)
        await interaction.response.edit_message(embed=embed, view=None)
        await safe_check_trios(interaction.client, interaction.user, interaction.channel)
