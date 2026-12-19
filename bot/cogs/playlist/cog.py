from discord.ext import commands

from cogs.music import MusicCog

from .autocomplete import PlaylistAutocomplete
from .commands.add import PlaylistAddCommand
from .commands.create import PlaylistCreateCommand
from .commands.delete import PlaylistDeleteCommand
from .commands.import_helpers import PlaylistImportHelpers
from .commands.import_playlist import PlaylistImportCommand
from .commands.list import PlaylistListCommand
from .commands.play import PlaylistPlayCommand
from .commands.play_helpers import PlaylistPlayHelpers
from .commands.remove import PlaylistRemoveCommand
from .commands.rename import PlaylistRenameCommand
from .commands.show import PlaylistShowCommand
from .youtube import extract_youtube_playlist


# Les commandes sont collectées dans l'ordre inverse du MRO :
# les mixins de commandes sont listés de la dernière à la première.
class PlaylistCog(
    PlaylistImportCommand,
    PlaylistRenameCommand,
    PlaylistDeleteCommand,
    PlaylistRemoveCommand,
    PlaylistShowCommand,
    PlaylistAddCommand,
    PlaylistListCommand,
    PlaylistCreateCommand,
    PlaylistPlayCommand,
    PlaylistImportHelpers,
    PlaylistPlayHelpers,
    PlaylistAutocomplete,
    commands.Cog,
):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # =========================================================
    # DATABASE
    # =========================================================

    @property
    def db(
        self,
    ):
        return self.bot.database

    # =========================================================
    # MUSIC COG
    # =========================================================

    def get_music_cog(self) -> MusicCog | None:

        cog = self.bot.get_cog("MusicCog")

        if isinstance(cog, MusicCog):
            return cog

        return None

    extract_youtube_playlist = staticmethod(extract_youtube_playlist)
