import discord
from discord.ext import commands

from services.permissions import minimal_invite_permissions

from .slash import PermissionsCommandMixin, SetupCommandMixin
from .views import WelcomeView
from .welcome import WelcomeMixin


class OnboardingCog(PermissionsCommandMixin, SetupCommandMixin, WelcomeMixin, commands.Cog):
    """Accueil à l'installation, /setup (modules + salons) et /permissions."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._invite_printed = False

    async def cog_load(self) -> None:
        # Le bouton « Configurer » des messages de bienvenue marche après un redémarrage.
        self.bot.add_view(WelcomeView())

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        if self._invite_printed or self.bot.user is None:
            return

        self._invite_printed = True

        # Étape 1 : lien d'installation avec le strict minimum de permissions.
        # Les autres sont demandées module par module (/setup puis /permissions).
        url = discord.utils.oauth_url(
            self.bot.user.id,
            permissions=minimal_invite_permissions(),
            scopes=("bot", "applications.commands"),
        )

        print(f"🔗 Lien d'invitation (permissions minimales) : {url}")
