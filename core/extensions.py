import discord
from discord.ext import commands

import config

EXTENSIONS = [
    "cogs.xp",
    "cogs.gifs",
    "cogs.webtoons",
    "cogs.general",
    "cogs.roles",
    "cogs.polls",
    "cogs.moderation",
    "cogs.games",
    "cogs.twitch",
    "cogs.music",
    "cogs.playlist",
]


async def load_extensions(bot: commands.Bot) -> None:
    for extension in EXTENSIONS:
        await bot.load_extension(extension)


async def sync_guild_commands(bot: commands.Bot) -> None:
    # Slash commands sur le serveur de développement
    guild = discord.Object(id=config.GUILD_ID)

    bot.tree.copy_global_to(guild=guild)

    synced = await bot.tree.sync(guild=guild)

    print(f"✅ {len(synced)} slash command(s) synchronisée(s).")