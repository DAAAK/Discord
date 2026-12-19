import discord
from discord.ext import commands


async def remove_stale_guild_commands(bot: commands.Bot) -> None:
    """Retire les anciennes commandes restées enregistrées serveur par serveur.

    Le bot publie toutes ses commandes globalement (sync_commands). Une commande enregistrée
    sur un seul serveur est donc un reste d'une ancienne version : elle apparaîtrait encore
    dans Discord (parfois en double) alors qu'elle n'existe plus dans le code.
    """
    await bot.wait_until_ready()
    removed = 0

    for guild in bot.guilds:
        try:
            stale = await bot.tree.fetch_commands(guild=guild)

            if not stale:
                continue

            bot.tree.clear_commands(guild=guild)
            await bot.tree.sync(guild=guild)
        except discord.HTTPException as error:
            print(f"⚠️ Nettoyage des commandes impossible sur {guild.name} : {error}")
            continue

        removed += len(stale)
        names = ", ".join(f"/{command.name}" for command in stale)
        print(f"🧹 {guild.name} : {len(stale)} ancienne(s) commande(s) retirée(s) ({names}).")

    if removed:
        print(f"🧹 {removed} ancienne(s) commande(s) de serveur supprimée(s) au total.")
