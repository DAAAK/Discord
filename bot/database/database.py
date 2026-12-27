from database.repositories.activity import ActivityRepository
from database.repositories.audit import AuditRepository
from database.repositories.backup import BackupRepository
from database.repositories.bonus import BonusRepository
from database.repositories.bot_commands import BotCommandsRepository
from database.repositories.bot_runs import BotRunsRepository
from database.repositories.clips import ClipsRepository
from database.repositories.draft import DraftRepository
from database.repositories.economy import EconomyRepository
from database.repositories.emoji_quiz import EmojiQuizRepository
from database.repositories.economy_games import EconomyGamesRepository
from database.repositories.gacha import GachaRepository
from database.repositories.gacha_animes import GachaAnimesRepository
from database.repositories.gacha_market import GachaMarketRepository
from database.repositories.gacha_claims import GachaClaimsRepository
from database.repositories.gacha_fusion import GachaFusionRepository
from database.repositories.gacha_trades import GachaTradeRepository
from database.repositories.gacha_ranking import GachaRankingRepository
from database.repositories.gifs import GifRepository
from database.repositories.gods import GodsRepository
from database.repositories.guild_settings import GuildSettingsRepository
from database.repositories.inventory import InventoryRepository
from database.repositories.level_roles import LevelRolesRepository
from database.repositories.music_history import MusicHistoryRepository
from database.repositories.options import GuildOptionsRepository
from database.repositories.perks import PerksRepository
from database.repositories.perks_more import PerksMoreRepository
from database.repositories.shop import ShopRepository
from database.repositories.quests import QuestsRepository
from database.repositories.playlists import (
    GuildPlaylistRepository,
    PlaylistBulkTrackRepository,
    PlaylistManageRepository,
    PlaylistTrackRemoveRepository,
    PlaylistTrackRepository,
    UserPlaylistRepository,
)
from database.repositories.streamers import StreamerRepository
from database.repositories.timers import TimersRepository
from database.repositories.warnings import WarningsRepository
from database.repositories.webtoons import WebtoonRepository
from database.repositories.xp_games import XPGamesRepository
from database.repositories.xp import (
    XPMembersRepository,
    XPQueryRepository,
    XPRankRepository,
    XPResetRepository,
    XPWriteRepository,
)


class Database(
    ClipsRepository,
    EmojiQuizRepository,
    GodsRepository,
    WebtoonRepository,
    GifRepository,
    XPQueryRepository,
    XPRankRepository,
    XPWriteRepository,
    XPMembersRepository,
    XPResetRepository,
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
    BotRunsRepository,
    BackupRepository,
    GachaRepository,
    GachaAnimesRepository,
    GachaMarketRepository,
    GachaTradeRepository,
    GachaFusionRepository,
    GachaClaimsRepository,
    GachaRankingRepository,
    QuestsRepository,
    DraftRepository,
    TimersRepository,
    ActivityRepository,
    EconomyRepository,
    EconomyGamesRepository,
    ShopRepository,
    PerksRepository,
    PerksMoreRepository,
    XPGamesRepository,
    BonusRepository,
    InventoryRepository,
    MusicHistoryRepository,
):
    """Point d'accès unique à PostgreSQL, composé des repositories par domaine."""