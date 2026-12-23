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
    """Publie les slash commands sur tous les serveurs où le bot est installé."""

    # Le bot ne s'utilise que dans un serveur (pas en message privé).
    for command in bot.tree.get_commands():
        command.guild_only = True

    synced = await bot.tree.sync()

    print(f"✅ {len(synced)} slash command(s) synchronisée(s) sur tous les serveurs.")

    # Les commandes supprimées du code disparaissent avec ce sync global ; les anciennes copies
    # enregistrées serveur par serveur sont retirées après le démarrage (core/stale_commands.py).
