import discord
from discord.ext import commands

import config
from core.extensions import load_extensions, sync_commands
from core.guild_commands import sync_guild, sync_if_language_changed, templates
from core.intents import build_intents
from core.lifecycle import AlertOnErrorMixin, announce_start, start_background, stop_background
from core.members import initialize_all_guilds, initialize_guild_members, register_new_member
from core.tree import ModuleCommandTree
from database import Database
from services.alerts import OwnerAlerts
from services.commands_catalog import list_commands
from events.messages import MessageEvents
from services.guild_settings import GuildSettingsService
from services.twitch import TwitchService
from services.xp import XPService


class DiscordBot(AlertOnErrorMixin, commands.Bot):

    def __init__(self):
        super().__init__(command_prefix="!", intents=build_intents(), tree_cls=ModuleCommandTree)

        self.database = Database(config.DATABASE_URL)
        self.guild_settings = GuildSettingsService(self.database)
        self.xp_service = XPService(self.database, self.guild_settings)

        self.twitch_service = TwitchService(client_id=config.TWITCH_CLIENT_ID, client_secret=config.TWITCH_CLIENT_SECRET)

        self.message_events = MessageEvents(self.xp_service, self.guild_settings)
        self.alerts = OwnerAlerts(self)

    async def setup_hook(self):
        print("Initialisation du bot...")

        await self.database.connect()

        if await self.database.test_connection():
            print("✅ Test PostgreSQL réussi.")

        # Table GuildSettings + migration des anciennes tables vers le multi-serveur
        await self.database.prepare_schema(config.GUILD_ID)

        await load_extensions(self)
        await sync_commands(self)

        # Liste des commandes pour le site + menus d'aide à actualiser si elle a changé
        self.commands_changed = await self.database.replace_bot_commands(list_commands(templates(self)))

        # Changements faits depuis le site d'administration (web/)
        await self.guild_settings.listen(self.on_settings_changed_from_web)

        await start_background(self)

    async def on_settings_changed_from_web(self, guild_id: int) -> None:
        guild = self.get_guild(guild_id)

        if guild is not None:
            print(f"🌐 Configuration de {guild.name} modifiée depuis le site.")
            await sync_if_language_changed(self, guild)
            self.dispatch("guild_configured", guild)

    async def on_message(self, message: discord.Message) -> None:
        await self.message_events.on_message(message)

        await self.process_commands(message)

    async def on_app_command_completion(self, interaction: discord.Interaction, command) -> None:
        # Statistiques d'utilisation, visibles sur le tableau de bord du site
        if interaction.guild_id is not None:
            await self.database.count_command(interaction.guild_id, command.extras.get("key", command.qualified_name))

    async def on_member_join(self, member: discord.Member):
        await register_new_member(self.database, member)

    async def on_guild_join(self, guild: discord.Guild):
        await sync_guild(self, guild)
        await initialize_guild_members(self.database, guild)

    async def close(self):
        if self.is_closed():
            return

        await stop_background(self)
        await self.guild_settings.close()
        await self.database.disconnect()
        await super().close()

    async def on_ready(self):
        if self.user is None:
            return

        print(f"✅ Connecté en tant que {self.user} sur {len(self.guilds)} serveur(s).")
        await announce_start(self)

        await initialize_all_guilds(self, self.database)
