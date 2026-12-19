import discord
from discord.ext import commands

import config

EXTENSIONS = [
    "cogs.onboarding",
    "cogs.welcome",
    "cogs.logs",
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


async def sync_commands(bot: commands.Bot) -> None:
    """Publie les slash commands sur tous les serveurs où le bot est installé."""

    # Le bot ne s'utilise que dans un serveur (pas en message privé).
    for command in bot.tree.get_commands():
        command.guild_only = True

    synced = await bot.tree.sync()

    print(f"✅ {len(synced)} slash command(s) synchronisée(s) sur tous les serveurs.")

    # Avant, les commandes étaient copiées sur GUILD_ID uniquement :
    # on retire ces copies pour ne pas les voir en double sur ce serveur.
    if config.GUILD_ID:
        guild = discord.Object(id=config.GUILD_ID)
        bot.tree.clear_commands(guild=guild)
        await bot.tree.sync(guild=guild)
