import discord


async def _fetch(bot, channel_id: int, message_id: int) -> discord.Message | None:
    channel = bot.get_channel(channel_id)

    if not isinstance(channel, discord.abc.Messageable):
        return None

    try:
        return await channel.fetch_message(message_id)
    except discord.HTTPException:
        return None


async def upsert_permanent_message(
    bot,
    guild_id: int,
    key: str,
    embed: discord.Embed,
    view: discord.ui.View | None = None,
    fallback_channel_id: int | None = None,
) -> discord.Message | None:
    """Met à jour le message permanent `key` du serveur, ou le crée.

    Le message vit dans le salon choisi pour le module `key` dans /setup
    (sinon dans `fallback_channel_id`). Son ID est stocké en base : plus besoin
    de le mettre dans le .env.
    """
    configured = await bot.guild_settings.channel_for(guild_id, key)
    target_id = configured or fallback_channel_id
    stored = await bot.database.get_guild_message(guild_id, key)

    old = await _fetch(bot, *stored) if stored else None

    # Le message existe déjà au bon endroit : on le met simplement à jour.
    if old is not None and (target_id is None or old.channel.id == target_id):
        await old.edit(embed=embed, view=view)
        return old

    channel = bot.get_channel(target_id) if target_id else None

    if not isinstance(channel, discord.TextChannel):
        return None

    try:
        message = await channel.send(embed=embed, view=view)
    except discord.HTTPException as error:
        print(f"⚠️ Message permanent '{key}' impossible à envoyer dans #{channel}: {error}")
        return None

    await bot.database.set_guild_message(guild_id, key, channel.id, message.id)

    # Le salon a changé dans /setup : on retire l'ancien message.
    if old is not None:
        try:
            await old.delete()
        except discord.HTTPException:
            pass

    return message
