"""Ce que donne chaque type d'article de la boutique (après paiement ; remboursé si ça échoue)."""
import discord

from cogs.gacha.rarity import BY_KEY, roll_rarity_at_least
from services.i18n import t

from .custom import EffectFailed, give_color

ASKS_INPUT = {"color", "crime"}  # le membre écrit sa couleur / son crime avant de payer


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


async def precheck(bot, member: discord.Member, item: dict) -> str | None:
    """Ce qui empêche l'achat, avant de payer (clé du message), ou None."""
    kind, guild = item["kind"], member.guild
    if kind == "role":
        return role_problem(member, guild.get_role(item["roleid"] or 0))
    if kind in ("xp_boost", "xp_pack") and not await bot.guild_settings.is_enabled(guild.id, "xp"):
        return "economy.needs_xp"
    if kind == "gacha" and (bot.get_cog("GachaCog") is None or not await bot.guild_settings.is_enabled(guild.id, "gacha")):
        return "economy.needs_gacha"
    if kind == "color" and not guild.me.guild_permissions.manage_roles:
        return "economy.role_forbidden"
    return None


async def apply(bot, interaction: discord.Interaction, item: dict, value, language: str) -> str:
    """Donne l'article au membre ; retourne la ligne à ajouter à l'annonce. Lève EffectFailed sinon."""
    member, kind = interaction.user, item["kind"]
    guild_id = member.guild.id

    if kind == "role":
        role = member.guild.get_role(item["roleid"])
        try:
            await member.add_roles(role, reason=f"Boutique : {item['name']}")
        except discord.HTTPException as error:
            raise EffectFailed("economy.role_forbidden") from error
        hours = item["durationhours"]
        return t(language, "economy.bought_until", role=role.mention, hours=hours) if hours else ""

    if kind == "xp_boost":
        until = await bot.database.add_xp_boost(guild_id, member.id, item["amount"], item["durationhours"])
        return t(language, "economy.boost_until", multiplier=f"×{item['amount'] / 100:g}",
                 when=f"<t:{int(until.timestamp())}:R>")

    if kind == "xp_pack":
        leveled_up, level, total = await bot.database.add_xp(guild_id, member.id, member.display_name, item["amount"])
        if leveled_up:
            await bot.xp_service.send_level_up(member, level, total, interaction.channel)
        return t(language, "economy.xp_added", xp=item["amount"])

    if kind == "gacha":  # le perso tiré s'affiche dans sa propre carte
        if not await bot.get_cog("GachaCog").draw(interaction, roll_rarity_at_least(item["rarity"]), None):
            raise EffectFailed("economy.refunded")
        return ""

    if kind == "streak_shield":
        return t(language, "economy.shield_bought", count=await bot.database.add_streak_shield(guild_id, member.id))

    if kind == "color":
        await give_color(bot, member, value)
        return t(language, "economy.color_done", color=f"#{value:06X}")

    if kind == "crime":
        await bot.database.set_crime(guild_id, member.id, value)
        return t(language, "economy.crime_done", crime=value)

    return t(language, "economy.bought_custom")  # custom : un admin s'en occupe


def describe(item: dict, language: str) -> str:
    """Ce que donne l'article, en une ligne (sous son nom dans /shop)."""
    kind = item["kind"]
    if kind == "role":
        role = f"<@&{item['roleid']}>"
        return t(language, "economy.item_role_hours", role=role, hours=item["durationhours"]) \
            if item["durationhours"] else t(language, "economy.item_role", role=role)
    if kind == "xp_boost":
        return t(language, "economy.item_xp_boost", multiplier=f"×{item['amount'] / 100:g}", hours=item["durationhours"])
    if kind == "xp_pack":
        return t(language, "economy.item_xp_pack", xp=item["amount"])
    if kind == "gacha":
        rarity = BY_KEY[item["rarity"]]
        return t(language, "economy.item_gacha", rarity=f"{rarity.emoji} {rarity.name(language)}")
    return t(language, f"economy.item_{kind}")
