import discord

from database import Database


async def initialize_guild_members(database: Database, guild: discord.Guild) -> None:
    """Ajoute chaque membre du serveur à la table XP (à 0 XP s'il est nouveau)."""
    members = [(member.id, member.display_name) for member in guild.members if not member.bot]

    # Une seule requête par serveur, même avec des milliers de membres.
    await database.ensure_members(guild.id, members)

    print(f"✅ {guild.name} : {len(members)} membres vérifiés dans UserXP.")


async def initialize_all_guilds(bot: discord.Client, database: Database) -> None:
    for guild in bot.guilds:
        await initialize_guild_members(database, guild)


async def register_new_member(database: Database, member: discord.Member) -> None:
    if member.bot:
        return

    await database.add_xp(member.guild.id, member.id, member.display_name, 0)

    print(f"👤 {member.display_name} ajouté à UserXP ({member.guild.name}).")
