import discord

from database import Database
from services.guild_settings import GuildSettingsService


def _assignable(role: discord.Role) -> bool:
    """Le bot ne peut donner que les rôles sous son rôle le plus haut, et pas les rôles gérés."""
    me = role.guild.me

    return not role.managed and me is not None and role < me.top_role


async def apply_level_roles(
    member: discord.Member,
    level: int,
    database: Database,
    guild_settings: GuildSettingsService,
) -> list[discord.Role]:
    """Donne les rôles de récompense correspondant au niveau et retire ceux qui ne le sont plus
    (XP baissée ou remise à zéro). Retourne les rôles ajoutés."""
    guild = member.guild

    if not await guild_settings.is_enabled(guild.id, "roles"):
        return []

    rewards = await database.get_level_roles(guild.id)

    if not rewards:
        return []

    reached = [guild.get_role(role_id) for lvl, role_id in rewards if lvl <= level]
    reached = [role for role in reached if role is not None and _assignable(role)]

    stack = (await guild_settings.options(guild.id, "xp"))["stackRoles"]
    wanted = reached if stack else reached[-1:]

    # Sans cumul : on retire les anciennes récompenses, on ne garde que la plus haute.
    reward_ids = {role_id for _, role_id in rewards}
    outdated = [r for r in member.roles if r.id in reward_ids and r not in wanted and _assignable(r)]
    added = [role for role in wanted if role not in member.roles]

    try:
        if outdated:
            await member.remove_roles(*outdated, reason=f"Récompense de niveau {level}")
        if added:
            await member.add_roles(*added, reason=f"Récompense de niveau {level}")
    except discord.HTTPException as error:
        print(f"⚠️ Rôles de niveau impossibles pour {member} sur {guild.name}: {error}")
        return []

    return added
