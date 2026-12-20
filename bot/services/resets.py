"""Remises à zéro (commandes /reset-xp et /reset-economy, et site via l'API interne du bot)."""
import discord

from services.xp.rewards import apply_level_roles


async def reset_xp(bot, guild: discord.Guild, user_id: int | None = None) -> int:
    """XP et niveau à zéro pour un membre (ou tout le serveur), rôles de niveau retirés.
    Retourne le nombre de membres qui avaient de l'XP."""
    database = bot.database
    if user_id is not None:
        user_ids = [user_id] if await database.reset_user_xp(guild.id, user_id) else []
    else:
        user_ids = await database.reset_guild_xp(guild.id)

    for member_id in user_ids:
        if (member := guild.get_member(member_id)) is not None:
            await apply_level_roles(member, 0, database, bot.guild_settings)
    return len(user_ids)


async def reset_economy(bot, guild: discord.Guild, user_id: int | None = None) -> int:
    """Pièces, série /daily, objets en réserve, boosts et historique à zéro (la personnalisation et les
    persos gacha restent). Retourne le nombre de membres qui avaient quelque chose."""
    return await bot.database.reset_economy(guild.id, user_id)


RESETS = {"xp": reset_xp, "economy": reset_economy}
