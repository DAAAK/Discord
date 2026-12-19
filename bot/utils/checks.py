import discord
from discord import app_commands


class MissingPermission(app_commands.CheckFailure):
    pass


class WrongChannel(app_commands.CheckFailure):
    def __init__(self, channel_id: int):
        self.channel_id = channel_id

        super().__init__(f"Commande limitée au salon {channel_id}")


def requires_permissions(**permissions: bool):
    """Commande réservée aux membres qui ont ces permissions Discord.

    Elle est aussi masquée pour les autres membres ; l'owner peut ajuster qui la voit
    dans Paramètres du serveur > Intégrations.
    """

    async def predicate(interaction: discord.Interaction) -> bool:
        member = interaction.user

        if not isinstance(member, discord.Member):
            raise MissingPermission()

        granted = member.guild_permissions

        if not granted.administrator and any(
            not getattr(granted, name) for name in permissions
        ):
            raise MissingPermission()

        return True

    def decorator(func):
        func = app_commands.default_permissions(**permissions)(func)
        func = app_commands.guild_only()(func)

        return app_commands.check(predicate)(func)

    return decorator


def channel_only(module_key: str):
    """Limite la commande au salon choisi pour ce module dans /setup (s'il y en a un)."""

    async def predicate(interaction: discord.Interaction) -> bool:
        if interaction.guild_id is None:
            return True

        channel_id = await interaction.client.guild_settings.channel_for(
            interaction.guild_id, module_key
        )

        if channel_id and interaction.channel_id != channel_id:
            raise WrongChannel(channel_id)

        return True

    return app_commands.check(predicate)
