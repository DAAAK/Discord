import discord

from .session import start_setup


class WelcomeView(discord.ui.View):
    """Bouton du message de bienvenue. Persistant : il marche encore après un redémarrage."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Configurer le serveur",
        emoji="⚙️",
        style=discord.ButtonStyle.primary,
        custom_id="onboarding:setup",
    )
    async def configure(self, interaction: discord.Interaction, _button) -> None:
        await start_setup(interaction)
