from database.repositories.commands import CommandRepository
from database.repositories.gifs import GifRepository
from database.repositories.playlists import (
    GuildPlaylistRepository,
    PlaylistBulkTrackRepository,
    PlaylistManageRepository,
    PlaylistTrackRemoveRepository,
    PlaylistTrackRepository,
    UserPlaylistRepository,
)
from database.repositories.streamers import StreamerRepository
from database.repositories.webtoons import WebtoonRepository
from database.repositories.xp import (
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
    CommandRepository,
    StreamerRepository,
    PlaylistManageRepository,
    UserPlaylistRepository,
    GuildPlaylistRepository,
    PlaylistTrackRepository,
    PlaylistTrackRemoveRepository,
    PlaylistBulkTrackRepository,
):
    """Point d'accès unique à PostgreSQL, composé des repositories par domaine."""