"""Achat d'un article de la boutique : vérifications, paiement, effet (ou pièces rendues), annonce."""
import discord

from database.repositories.shop import ShopError
from services.economy import coins
from services.i18n import t

from .custom import EffectFailed
from .effects import apply, precheck


async def _reply(interaction: discord.Interaction, text: str, ephemeral: bool) -> None:
    mentions = discord.AllowedMentions.none()
    if interaction.response.is_done():
        await interaction.followup.send(text, ephemeral=ephemeral, allowed_mentions=mentions)
    else:
        await interaction.response.send_message(text, ephemeral=ephemeral, allowed_mentions=mentions)


async def buy_item(cog, interaction: discord.Interaction, item_id: int, value=None) -> None:
    """`value` : la couleur ou le crime écrit par le membre (articles color / crime)."""
    bot, guild, member = cog.bot, interaction.guild, interaction.user
    language = await bot.guild_settings.language(guild.id)
    options = await bot.guild_settings.options(guild.id, "economy")
    item = next((i for i in await bot.database.get_shop_items(guild.id) if i["id"] == item_id), None)

    problem = "economy.shop_missing" if item is None else await precheck(bot, member, item)
    if problem:
        await _reply(interaction, t(language, problem), True)
        return
    if item["kind"] == "gacha":  # le tirage (AniList) peut prendre quelques secondes
        await interaction.response.defer()

    try:
        item, balance, purchase = await bot.database.buy_shop_item(guild.id, member.id, item_id)
    except ShopError as error:
        current = coins(await bot.database.get_balance(guild.id, member.id), options)
        await _reply(interaction, t(language, f"economy.shop_{error.reason}", balance=current), True)
        return

    try:
        extra = await apply(bot, interaction, item, value, language)
    except EffectFailed as error:
        await bot.database.refund_shop_purchase(purchase)
        if error.key:
            await _reply(interaction, t(language, error.key), True)
        return

    text = t(language, "economy.bought", user=member.mention, item=item["name"], price=coins(item["price"], options))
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
