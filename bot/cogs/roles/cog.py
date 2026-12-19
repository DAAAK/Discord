from discord.ext import commands

from .slash import LevelRolesMixin, RolePanelMixin, RolesInfoMixin
from .views import RoleButton


class RolesCog(RolePanelMixin, LevelRolesMixin, RolesInfoMixin, commands.Cog):
    """/roles, récompenses de niveau et rôles en libre-service."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        # Tous les boutons « rolepanel:<id> », même ceux publiés avant un redémarrage ou par le site.
        self.bot.add_dynamic_items(RoleButton)

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(RoleButton)
