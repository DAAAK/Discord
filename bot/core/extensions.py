from discord.ext import commands

EXTENSIONS = [
    "cogs.onboarding",
    "cogs.stats",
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
    "cogs.blindtest",
    "cogs.gacha",
    "cogs.economy",
    "cogs.twitch",
    "cogs.music",
    "cogs.playlist",
    "cogs.clips",
    "cogs.krosmoz",
    "cogs.quests",
]


async def load_extensions(bot: commands.Bot) -> None:
    for extension in EXTENSIONS:
        await bot.load_extension(extension)


async def sync_commands(bot: commands.Bot) -> None:
    """Retire les anciennes commandes globales : chaque serveur reçoit les siennes, dans sa langue
    (core/guild_commands.py, publiées serveur par serveur une fois le bot connecté)."""
    bot.command_templates = bot.tree.get_commands()
    bot.tree.clear_commands(guild=None)
    await bot.tree.sync()
