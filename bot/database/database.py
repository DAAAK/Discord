from database.repositories.audit import AuditRepository
from database.repositories.bot_commands import BotCommandsRepository
from database.repositories.gifs import GifRepository
from database.repositories.guild_settings import GuildSettingsRepository
from database.repositories.level_roles import LevelRolesRepository
from database.repositories.options import GuildOptionsRepository
from database.repositories.playlists import (
    GuildPlaylistRepository,
    PlaylistBulkTrackRepository,
    PlaylistManageRepository,
    PlaylistTrackRemoveRepository,
    PlaylistTrackRepository,
    UserPlaylistRepository,
)
from database.repositories.streamers import StreamerRepository
from database.repositories.warnings import WarningsRepository
from database.repositories.webtoons import WebtoonRepository
from database.repositories.xp import (
    XPMembersRepository,
    XPQueryRepository,
    XPRankRepository,
    XPWriteRepository,
)


class Database(
    WebtoonRepository,
    GifRepository,
    XPQueryRepository,
    XPRankRepository,
    XPWriteRepository,
    XPMembersRepository,
    BotCommandsRepository,
    StreamerRepository,
    PlaylistManageRepository,
    UserPlaylistRepository,
    GuildPlaylistRepository,
    PlaylistTrackRepository,
    PlaylistTrackRemoveRepository,
    PlaylistBulkTrackRepository,
    GuildSettingsRepository,
    GuildOptionsRepository,
    LevelRolesRepository,
    AuditRepository,
    WarningsRepository,
):
    """Point d'accès unique à PostgreSQL, composé des repositories par domaine."""