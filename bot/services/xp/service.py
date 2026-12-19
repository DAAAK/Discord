from datetime import datetime, timedelta, timezone

import discord

from database import Database
from services.guild_settings import GuildSettingsService
from services.i18n import t
from services.xp.rewards import apply_level_roles
from utils.templates import fill_template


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

        leveled_up, new_level, new_xp = await self.database.add_xp(
            message.guild.id, message.author.id, message.author.display_name, options["xpPerMessage"]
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
        """Annonce dans le salon choisi au /setup (sinon celui du message) + rôles de niveau."""

        if not isinstance(user, discord.Member):
            return

        guild = user.guild
        added = await apply_level_roles(user, level, self.database, self.guild_settings)

        channel_id = await self.guild_settings.channel_for(guild.id, "xp")
        channel = guild.get_channel(channel_id) if channel_id else fallback_channel

        if channel is None:
            return

        options = await self.guild_settings.options(guild.id, "xp")
        language = await self.guild_settings.language(guild.id)

        embed = discord.Embed(
            title=t(language, "levelup.title"),
            description=fill_template(options["levelUpMessage"], user, guild, level=level),
            color=discord.Color.gold(),
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.set_footer(text=f"XP: {xp}")

        if added:
            embed.add_field(name=t(language, "levelup.reward"), value=" ".join(role.mention for role in added))

        try:
            await channel.send(embed=embed)
        except discord.HTTPException as error:
            print(f"⚠️ Level up impossible à envoyer dans {channel}: {error}")
