from datetime import datetime, timedelta, timezone

import discord

from database import Database
from services.economy import gained_text, reward_level_up
from services.guild_settings import GuildSettingsService
from services.xp.announce import announce_level_up


class XPService:
    """XP par message. Les valeurs (XP, délai, salons ignorés, message) se règlent sur le site."""

    def __init__(self, database: Database, guild_settings: GuildSettingsService):
        self.database = database
        self.guild_settings = guild_settings

        # Dernier gain par (serveur, membre) : l'XP est propre à chaque serveur.
        self.cooldowns: dict[tuple[int, int], datetime] = {}

    async def process_message(self, message: discord.Message) -> None:

        # Pas d'XP aux bots, ni en message privé
        if message.author.bot or message.guild is None:
            return

        options = await self.guild_settings.options(message.guild.id, "xp")
        ignored = set(options["ignoredChannels"])
        category = getattr(message.channel, "category_id", None)

        # Salon (ou catégorie) où l'on ne gagne pas d'XP
        if str(message.channel.id) in ignored or (category and str(category) in ignored):
            return

        key = (message.guild.id, message.author.id)
        now = datetime.now(timezone.utc)
        last = self.cooldowns.get(key)

        if last is not None and now - last < timedelta(seconds=options["cooldownSeconds"]):
            return

        # Le délai est enregistré AVANT l'ajout BDD
        self.cooldowns[key] = now

        # Boost d'XP acheté à la boutique (200 = ×2)
        multiplier = await self.database.get_xp_multiplier(message.guild.id, message.author.id)
        leveled_up, new_level, new_xp = await self.database.add_xp(
            message.guild.id, message.author.id, message.author.display_name,
            options["xpPerMessage"] * multiplier // 100,
        )

        if leveled_up:
            await self.send_level_up(message.author, new_level, new_xp, message.channel)

    async def send_level_up(
        self,
        user: discord.abc.User,
        level: int,
        xp: int,
        fallback_channel: discord.abc.Messageable | None = None,
    ) -> None:
        """Annonce le passage de niveau (message + carte) et donne les rôles de niveau."""
        bonus = ""
        if isinstance(user, discord.Member):  # pièces du passage de niveau (module Économie)
            gained, options = await reward_level_up(self, user)
            language = await self.guild_settings.language(user.guild.id)
            bonus = gained_text(language, gained, options)

        await announce_level_up(self.database, self.guild_settings, user, level, xp, fallback_channel, bonus)
