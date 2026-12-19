from dataclasses import dataclass, field

import discord


@dataclass
class SetupSession:
    """État d'un /setup en cours (un par administrateur qui configure)."""

    bot: discord.Client
    guild: discord.Guild
    user_id: int
    modules: list[str] = field(default_factory=list)
    channels: dict[str, int] = field(default_factory=dict)


def is_admin(interaction: discord.Interaction) -> bool:
    member = interaction.user

    return isinstance(member, discord.Member) and member.guild_permissions.manage_guild


class SessionView(discord.ui.View):
    """Vue réservée à l'administrateur qui a lancé /setup."""

    def __init__(self, session: SetupSession):
        super().__init__(timeout=600)
        self.session = session

    def render(self) -> dict:
        raise NotImplementedError

    async def go_to(self, interaction: discord.Interaction, view: "SessionView") -> None:
        await interaction.response.edit_message(**view.render(), view=view)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.session.user_id:
            return True

        await interaction.response.send_message(
            "❌ Cette configuration a été lancée par quelqu'un d'autre.", ephemeral=True
        )
        return False


async def start_setup(interaction: discord.Interaction) -> None:
    """Point d'entrée commun à /setup et au bouton du message de bienvenue."""
    from .modules import ModulesView

    if interaction.guild is None or not is_admin(interaction):
        await interaction.response.send_message(
            "❌ Il faut la permission **Gérer le serveur** pour me configurer.", ephemeral=True
        )
        return

    bot = interaction.client
    settings = await bot.guild_settings.get(interaction.guild.id) or {}

    session = SetupSession(
        bot=bot,
        guild=interaction.guild,
        user_id=interaction.user.id,
        modules=list(settings.get("modules", [])),
        channels=dict(settings.get("channels", {})),
    )

    view = ModulesView(session)
    await interaction.response.send_message(**view.render(), view=view, ephemeral=True)
