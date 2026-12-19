import discord
from discord import app_commands

from services.i18n import t
from services.i18n.commands import describe
from services.permissions import MODULES, module_for_cog, module_label

FIELD_LIMIT = 1024


def admin_commands(tree: app_commands.CommandTree, granted: discord.Permissions) -> dict[str | None, list]:
    """Commandes d'administration permises avec `granted`, par module (None : /setup...)."""
    result: dict[str | None, list] = {}

    for command in tree.walk_commands():
        if isinstance(command, app_commands.Group):
            continue

        required = (command.root_parent or command).default_permissions
        if required is None or not (granted.administrator or required <= granted):
            continue

        module = module_for_cog(type(command.binding).__name__) if command.binding else None
        result.setdefault(module.key if module else None, []).append(command)

    return result


class HelpAdminCommandMixin:

    @app_commands.command(name="help-admin", description="Liste les commandes d'administration auxquelles tu as accès.")
    async def help_admin(self, interaction: discord.Interaction) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        granted = getattr(interaction.user, "guild_permissions", discord.Permissions.none())
        found = admin_commands(self.bot.tree, granted)
        embed = discord.Embed(title=t(language, "help.admin_title"), color=discord.Color.dark_red())

        sections = [(None, t(language, "help.admin_general"))] + [
            (key, f"{module.emoji} {module_label(module, language)}") for key, module in MODULES.items()
            if await self.bot.guild_settings.is_enabled(interaction.guild_id, key)
        ]

        for key, title in sections:
            lines = [f"`/{c.qualified_name}` — {describe(c.description, language)}"
                     for c in sorted(found.get(key, []), key=lambda c: c.qualified_name)]
            if lines:
                embed.add_field(name=title, value="\n".join(lines)[:FIELD_LIMIT], inline=False)

        embed.description = None if embed.fields else t(language, "help.admin_none")
        embed.set_footer(text=t(language, "help.admin_footer"))
        await interaction.response.send_message(embed=embed, ephemeral=True)
