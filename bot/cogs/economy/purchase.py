"""Achat d'un article de la boutique : vérifications, paiement, effet (ou pièces rendues), annonce."""
import discord

from database.repositories.shop import ShopError
from services.economy import coins
from services.i18n import t

from .custom import EffectFailed
from .context import Purchase
from .effects import SLOW, apply, precheck


async def _reply(interaction: discord.Interaction, text: str, ephemeral: bool) -> None:
    mentions = discord.AllowedMentions.none()
    if interaction.response.is_done():
        await interaction.followup.send(text, ephemeral=ephemeral, allowed_mentions=mentions)
    else:
        await interaction.response.send_message(text, ephemeral=ephemeral, allowed_mentions=mentions)


async def buy_item(cog, interaction: discord.Interaction, item_id: int, value=None,
                   recipient: discord.Member | None = None) -> None:
    """`value` : la couleur ou le crime écrit par le membre. `recipient` : cadeau pour ce membre."""
    bot, guild, payer = cog.bot, interaction.guild, interaction.user
    member = recipient or payer
    language = await bot.guild_settings.language(guild.id)
    options = await bot.guild_settings.options(guild.id, "economy")
    item = next((i for i in await bot.database.get_shop_items(guild.id) if i["id"] == item_id), None)

    problem = "economy.shop_missing" if item is None else await precheck(bot, member, item, recipient is not None)
    if problem:
        await _reply(interaction, t(language, problem), True)
        return
    if item["kind"] in SLOW:  # tirages AniList : peut prendre quelques secondes
        await interaction.response.defer()

    try:
        item, balance, purchase = await bot.database.buy_shop_item(guild.id, payer.id, item_id)
    except ShopError as error:
        current = coins(await bot.database.get_balance(guild.id, payer.id), options)
        await _reply(interaction, t(language, f"economy.shop_{error.reason}", balance=current), True)
        return

    try:
        extra = await apply(Purchase(bot, interaction, member, item, value, language, options))
    except EffectFailed as error:
        await bot.database.refund_shop_purchase(purchase)
        if error.key:
            await _reply(interaction, t(language, error.key), True)
        return

    gift = f"{item['name']} ({payer.mention})" if recipient else item["name"]
    await bot.database.log_reward(guild.id, member.id, "gift" if recipient else "shop", gift)
    price = coins(item["price"], options)
    text = t(language, "economy.gifted", user=payer.mention, target=member.mention, item=item["name"], price=price) \
        if recipient else t(language, "economy.bought", user=payer.mention, item=item["name"], price=price)
    text += f"\n{extra}" if extra else ""
    await _reply(interaction, text, False)
    await interaction.followup.send(t(language, "economy.balance_left", balance=coins(balance, options)), ephemeral=True)
    await _announce(bot, guild, interaction.channel_id, text)


async def _announce(bot, guild: discord.Guild, current_channel: int, text: str) -> None:
    """Annonce aussi l'achat dans le salon de la boutique choisi au /setup (pour les admins)."""
    channel_id = await bot.guild_settings.channel_for(guild.id, "economy")
    channel = guild.get_channel(channel_id) if channel_id and channel_id != current_channel else None
    if channel is not None:
        try:
            await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            pass
