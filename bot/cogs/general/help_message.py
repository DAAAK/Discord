import discord
from discord.ext import commands

from database import Database
from core.guild_commands import templates
from services.commands_catalog import list_commands
from services.i18n import t
from services.i18n.command_names import command_description, slash
from services.permissions import MODULES, module_label
from utils.permanent_message import upsert_permanent_message

FIELD_LIMIT = 1024


def _chunks(lines: list[str]) -> list[str]:
    """Découpe les lignes en blocs qui tiennent dans un champ d'embed."""
    chunks, current = [], ""

    for line in lines:
        if current and len(current) + len(line) + 1 > FIELD_LIMIT:
            chunks.append(current)
            current = ""
        current = f"{current}\n{line}" if current else line

    return [*chunks, current] if current else chunks


class HelpMessageMixin:
    """Menu d'aide généré depuis les commandes du code, pour les modules activés du serveur."""

    bot: commands.Bot
    database: Database

    async def build_help_embed(self, guild_id: int) -> discord.Embed:
        language = await self.bot.guild_settings.language(guild_id)
        embed = discord.Embed(title=t(language, "help.title"), color=discord.Color.green())
        everything = list_commands(templates(self.bot))

        for module in MODULES.values():
            if not await self.bot.guild_settings.is_enabled(guild_id, module.key):
                continue

            lines = [
                f"`{slash(command.name, language)}` — {command_description(command.name, language, command.description)}"
                for command in everything
                if command.module == module.key and not command.staff
            ]

            for index, chunk in enumerate(_chunks(lines)):
                name = f"{module.emoji} {module_label(module, language)}" if index == 0 else "\u200b"
                embed.add_field(name=name, value=chunk, inline=False)

        if not embed.fields:
            embed.description = t(language, "help.empty")

        embed.set_footer(text=t(language, "help.footer"))
        return embed

    async def refresh_help_message(self, guild_id: int, fallback_channel_id: int | None = None) -> bool:
        embed = await self.build_help_embed(guild_id)

        message = await upsert_permanent_message(
            self.bot, guild_id, "help", embed, fallback_channel_id=fallback_channel_id
        )

        return message is not None
