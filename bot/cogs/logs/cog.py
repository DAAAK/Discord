import discord
from discord.ext import commands

from services.modlog import log_embed, send_log, was_banned_by_bot


class LogsCog(commands.Cog):
    """Journal du serveur : bans/débans et messages supprimés ou modifiés.

    Les sanctions faites avec le bot (/ban, /kick, /warn, /timeout, /purge) sont
    journalisées directement par leurs commandes, avec le modérateur.
    """

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        if was_banned_by_bot(guild.id, user.id):
            return

        await send_log(self.bot, guild, log_embed(
            "🔨 Membre banni", discord.Color.red(), membre=f"{user} ({user.id})",
        ))

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        await send_log(self.bot, guild, log_embed(
            "♻️ Membre débanni", discord.Color.green(), membre=f"{user} ({user.id})",
        ))

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.guild is None or message.author.bot:
            return

        await send_log(self.bot, message.guild, log_embed(
            "🗑️ Message supprimé", discord.Color.dark_red(),
            auteur=f"{message.author.mention} ({message.author.id})",
            salon=message.channel.mention,
            contenu=message.content or "*(pièce jointe ou embed)*",
        ))

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if after.guild is None or after.author.bot or before.content == after.content:
            return

        await send_log(self.bot, after.guild, log_embed(
            "✏️ Message modifié", discord.Color.blue(),
            auteur=f"{after.author.mention} ({after.author.id})",
            salon=f"{after.channel.mention} · [voir]({after.jump_url})",
            avant=before.content or "—",
            après=after.content or "—",
        ))
