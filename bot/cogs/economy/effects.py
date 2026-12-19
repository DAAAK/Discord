"""Ce que donne chaque type d'article de la boutique (après paiement ; remboursé si ça échoue)."""
import discord

from .context import Purchase
from .give_basic import BASIC
from .give_more import MORE

HANDLERS = {**BASIC, **MORE}
ASKS_INPUT = {"color", "crime"}  # le membre écrit sa couleur / son crime avant de payer
NOT_GIFTABLE = {"color", "crime"}  # choix personnels : pas en cadeau
SLOW = {"gacha", "gacha_pack", "mystery_box"}  # tirages AniList : réponse différée
NEEDS = {"xp_boost": "xp", "xp_pack": "xp", "gacha": "gacha", "gacha_pack": "gacha"}


def role_problem(member: discord.Member, role: discord.Role | None) -> str | None:
    """Clé du message d'erreur si le rôle ne peut pas être donné, sinon None."""
    if role is None:
        return "economy.role_missing"
    if role in member.roles:
        return "economy.role_owned"
    me = member.guild.me
    if role.managed or not me.guild_permissions.manage_roles or role >= me.top_role:
        return "economy.role_forbidden"
    return None


async def precheck(bot, member: discord.Member, item: dict, gift: bool = False) -> str | None:
    """Ce qui empêche l'achat pour `member`, avant de payer (clé du message), ou None."""
    kind, guild = item["kind"], member.guild
    if gift and kind in NOT_GIFTABLE:
        return "economy.not_giftable"
    if kind == "role":
        return role_problem(member, guild.get_role(item["roleid"] or 0))
    module = NEEDS.get(kind)
    if module and not await bot.guild_settings.is_enabled(guild.id, module):
        return f"economy.needs_{module}"
    if module == "gacha" and bot.get_cog("GachaCog") is None:
        return "economy.needs_gacha"
    if kind == "color" and not guild.me.guild_permissions.manage_roles:
        return "economy.role_forbidden"
    if kind == "badge" and any(b["itemid"] == item["id"] for b in await bot.database.get_badges(guild.id, member.id)):
        return "economy.badge_owned"
    if kind == "golden_poster" and (await bot.database.get_perks(guild.id, member.id))["goldposter"]:
        return "economy.gold_owned"
    return None


async def apply(purchase: Purchase) -> str:
    """Donne l'article ; retourne la ligne à ajouter à l'annonce. Lève EffectFailed sinon."""
    return await HANDLERS[purchase.item["kind"]](purchase)
