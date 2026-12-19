"""Achat d'un article de la boutique : vérifications, paiement, rôle donné (ou pièces rendues), annonce."""
import discord

from database.repositories.shop import ShopError
from services.economy import coins
from services.i18n import t


def _role_problem(member: discord.Member, role: discord.Role | None) -> str | None:
    """Clé du message d'erreur si le rôle ne peut pas être donné, sinon None."""
    if role is None:
        return "economy.role_missing"
    if role in member.roles:
        return "economy.role_owned"
    me = member.guild.me
    if role.managed or not me.guild_permissions.manage_roles or role >= me.top_role:
        return "economy.role_forbidden"
    return None


async def buy_item(cog, interaction: discord.Interaction, item_id: int) -> None:
    bot, guild, member = cog.bot, interaction.guild, interaction.user
    language = await bot.guild_settings.language(guild.id)
    options = await bot.guild_settings.options(guild.id, "economy")
    item = next((i for i in await bot.database.get_shop_items(guild.id) if i["id"] == item_id), None)
    role = guild.get_role(item["roleid"]) if item and item["roleid"] else None

    if item is None:
        problem = "economy.shop_missing"
    else:
        problem = _role_problem(member, role) if item["roleid"] else None
    if problem:
        await interaction.response.send_message(t(language, problem), ephemeral=True)
        return

    try:
        item, balance, purchase = await bot.database.buy_shop_item(guild.id, member.id, item_id)
    except ShopError as error:
        current = coins(await bot.database.get_balance(guild.id, member.id), options)
        await interaction.response.send_message(t(language, f"economy.shop_{error.reason}", balance=current),
                                                ephemeral=True)
        return

    if role is not None:
        try:
            await member.add_roles(role, reason=f"Boutique : {item['name']}")
        except discord.HTTPException:
            await bot.database.refund_shop_purchase(purchase)
            await interaction.response.send_message(t(language, "economy.role_forbidden"), ephemeral=True)
            return

    text = t(language, "economy.bought", user=member.mention, item=item["name"], price=coins(item["price"], options))
    if role is not None and item["durationhours"]:
        text += "\n" + t(language, "economy.bought_until", role=role.mention, hours=item["durationhours"])
    elif role is None:
        text += "\n" + t(language, "economy.bought_custom")

    await interaction.response.send_message(text, allowed_mentions=discord.AllowedMentions.none())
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
