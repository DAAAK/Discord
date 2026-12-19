import discord
from discord.ext import commands

from services.images.welcome_card import generate_welcome_card
from utils.templates import fill_template


class WelcomeCog(commands.Cog):
    """Messages d'arrivée et de départ (texte et image réglables sur le site)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        settings = self.bot.guild_settings

        if not await settings.is_enabled(guild.id, "welcome"):
            return None

        channel_id = await settings.channel_for(guild.id, "welcome")
        channel = guild.get_channel(channel_id) if channel_id else guild.system_channel

        return channel if isinstance(channel, discord.TextChannel) else None

    async def _announce(self, member: discord.Member, joining: bool) -> None:
        if member.bot:
            return

        channel = await self._channel(member.guild)

        if channel is None:
            return

        options = await self.bot.guild_settings.options(member.guild.id, "welcome")

        if not joining and not options["leaveEnabled"]:
            return

        text = fill_template(options["joinMessage" if joining else "leaveMessage"], member, member.guild)
        path = None

        try:
            if options["sendImage"] and channel.permissions_for(member.guild.me).attach_files:
                path = await generate_welcome_card(member, joining)
                await channel.send(text, file=discord.File(path, filename="bienvenue.png"))
            else:
                await channel.send(text)
        except Exception as error:  # une image ratée ne doit pas empêcher le message
            print(f"⚠️ Image de {'bienvenue' if joining else 'départ'} ratée sur {member.guild.name}: {error}")
            await channel.send(text)
        finally:
            if path is not None:
                path.unlink(missing_ok=True)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        await self._announce(member, joining=True)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        await self._announce(member, joining=False)
