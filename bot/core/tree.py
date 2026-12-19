import discord
from discord import app_commands

from services.i18n import t
from services.permissions import module_for_cog, module_label
from utils.checks import MissingPermission, WrongChannel


def _expired(error: Exception) -> bool:
    original = getattr(error, "original", error)
    return isinstance(original, discord.NotFound) and original.code == 10062


class ModuleCommandTree(app_commands.CommandTree):
    """Refuse les commandes d'un module que le serveur n'a pas activé dans /setup."""

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        command = interaction.command

        if interaction.guild_id is None or command is None or command.binding is None:
            return True

        module = module_for_cog(type(command.binding).__name__)

        if module is None:
            return True

        settings = self.client.guild_settings

        if await settings.is_enabled(interaction.guild_id, module.key):
            return True

        # Pas de réponse possible pendant une autocomplétion.
        if interaction.type is discord.InteractionType.application_command:
            language = await settings.language(interaction.guild_id)
            text = t(language, "tree.module_disabled", emoji=module.emoji, label=module_label(module, language))
            await interaction.response.send_message(text, ephemeral=True)

        return False

    async def on_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        # Interaction expirée (plus de 3 s sans réponse, ou déjà prise par une autre instance
        # du bot) : on ne peut plus rien envoyer, inutile d'empiler les erreurs.
        if _expired(error):
            name = interaction.command.name if interaction.command else "?"
            print(f"⏱️ /{name} : interaction expirée avant la réponse (bot bloqué, ou 2 instances avec le même token ?)")
            return

        # Vrai bug dans une commande (pas une permission manquante) : le propriétaire est prévenu.
        if isinstance(error, app_commands.CommandInvokeError):
            name = interaction.command.qualified_name if interaction.command else "?"
            await self.client.alerts.error(f"/{name}", error.original)

        # Filet de sécurité pour les cogs sans gestionnaire d'erreurs.
        if interaction.response.is_done():
            if not isinstance(error, (MissingPermission, WrongChannel)):
                await super().on_error(interaction, error)
            return

        language = await self.client.guild_settings.language(interaction.guild_id)

        if isinstance(error, MissingPermission):
            message = t(language, "tree.missing_permission")
        elif isinstance(error, WrongChannel):
            message = t(language, "tree.wrong_channel", channel=error.channel_id)
        else:
            await super().on_error(interaction, error)
            message = t(language, "tree.error")

        await interaction.response.send_message(message, ephemeral=True)
