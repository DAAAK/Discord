import discord
from discord.ext import commands

import config
from database import Database


async def initialize_guild_users(bot: commands.Bot, database: Database) -> None:
    guild = bot.get_guild(config.GUILD_ID)

    if guild is None:
        print(f"⚠️ Serveur {config.GUILD_ID} " "introuvable.")
        return

    print(f"👥 Initialisation des membres " f"de {guild.name}...")

    count = 0

    for member in guild.members:

        if member.bot:
            continue

        await database.add_xp(member.id, member.display_name, 0)

        count += 1

    print(f"✅ {count} membres vérifiés " f"dans UserXP.")


async def register_new_member(database: Database, member: discord.Member) -> None:
    if member.bot:
        return

    if member.guild.id != config.GUILD_ID:
        return

    await database.add_xp(member.id, member.display_name, 0)

    print(f"👤 {member.display_name} " "ajouté à UserXP.")