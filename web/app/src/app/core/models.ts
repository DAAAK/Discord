export interface DiscordUser {
  id: string;
  username: string;
  global_name: string | null;
  avatar: string | null;
}

export interface Me {
  user: DiscordUser;
  isOwner: boolean;
}

export interface GuildSummary {
  id: string;
  name: string;
  icon: string | null;
  botPresent: boolean;
  managedByMe: boolean;
  configured: boolean;
  inviteUrl: string | null;
}

export interface ModuleInfo {
  key: string;
  label: string;
  emoji: string;
  description: string;
  permissions: string[];
  channel: string | null;
}

export interface Catalog {
  permissions: Record<string, { label: string; reason: string }>;
  modules: ModuleInfo[];
  options: Record<string, Record<string, unknown>>;
  placeholders: Record<string, string>;
  /** Langues du bot : code -> nom */
  languages: Record<string, string>;
}

/** Statut public du bot (page /status) */
export interface BotStatus {
  reachable: boolean;
  online: boolean;
  latencyMs?: number | null;
  startedAt?: string | null;
  uptimeSeconds?: number;
  guilds?: number;
  members?: number;
  voiceConnections?: number;
  version?: string | null;
  error?: string;
}

export interface Playlist {
  id: string;
  name: string;
  userId: string;
  createdAt: string;
  trackCount: number;
  /** Durée totale en secondes */
  duration: number;
}

export interface Track {
  id?: string;
  title: string;
  url: string;
  uploader?: string | null;
  duration?: number | null;
  thumbnail?: string | null;
  position?: number;
}

export interface GuildSettings {
  modules: string[];
  channels: Record<string, string>;
}

export interface PermissionLine {
  name: string;
  label: string;
  reason: string;
  status: 'ok' | 'missing' | 'unneeded';
  neededBy: string[];
}

export interface GuildDetails {
  guild: { id: string; name: string; icon: string | null; memberCount: number | null };
  settings: GuildSettings | null;
  channels: { id: string; name: string; category: string | null }[];
  categories: { id: string; name: string }[];
  roles: RoleInfo[];
  permissions: PermissionLine[];
  fixPermissionsUrl: string;
  /** La personne connectée est propriétaire du serveur : onglet Remises à zéro */
  isGuildOwner: boolean;
}

export function guildIcon(guild: { id: string; icon: string | null }): string | null {
  return guild.icon ? `https://cdn.discordapp.com/icons/${guild.id}/${guild.icon}.png?size=128` : null;
}

export function userAvatar(user: DiscordUser): string {
  return user.avatar
    ? `https://cdn.discordapp.com/avatars/${user.id}/${user.avatar}.png?size=64`
    : 'https://cdn.discordapp.com/embed/avatars/0.png';
}

export interface RoleInfo {
  id: string;
  name: string;
  color: number;
  assignable: boolean;
}

export interface LeaderboardMember {
  userId: string;
  userName: string;
  xp: number;
  level: number;
}

export interface AuditEntry {
  id: string;
  guildId: string;
  guildName?: string;
  actorId: string | null;
  actorName: string | null;
  source: 'bot' | 'site';
  action: string;
  details: Record<string, unknown>;
  createdAt: string;
}

export interface OwnerStats {
  guildCount: number;
  memberCount: number;
  configuredCount: number;
  topCommands: { command: string; uses: number }[];
  guilds: { id: string; name: string; icon: string | null; memberCount: number | null; configured: boolean; commandUses: number }[];
  recentChanges: AuditEntry[];
}

export type ContentKind = 'gifs' | 'webtoons' | 'streamers';

/** Slash command du bot (liste écrite en base par le bot à son démarrage). */
export interface BotCommand {
  /** Nom sur un serveur en français (ex. « pieces ajouter ») */
  name: string;
  description: string;
  /** Nom sur un serveur en anglais (ex. « coins add ») */
  nameEn: string;
  /** Traduction anglaise, si elle existe */
  descriptionEn: string | null;
  module: string | null;
  staff: boolean;
}

export function roleColor(role: { color: number }): string {
  return role.color ? `#${role.color.toString(16).padStart(6, '0')}` : 'var(--muted)';
}

/** Une des meilleures cartes du gacha (classement AniList), avec son propriétaire sur le serveur */
export interface BestCard {
  rank: number;
  id: number;
  name: string;
  anime: string | null;
  image: string | null;
  url: string | null;
  rarity: string;
  owner: string | null;
  ownerName: string | null;
  mine: boolean;
}

export interface BestCards {
  page: number;
  size: number;
  lastPage: number;
  guild: { id: string; name: string };
  rarities: GachaRarity[];
  cards: BestCard[];
}

export interface BestSearch {
  /** Cartes déjà recopiées du classement AniList par le bot (sur `total`) : la recherche se complète au fil du chargement */
  loaded: number;
  total: number;
  cards: BestCard[];
}

export interface GachaRarity {
  key: string;
  label: string;
  labelEn: string;
  emoji: string;
  stars: number;
  color: string;
  ranks: [number, number];
  chance: number;
  xp: number;
  /** Valeur d'un perso de cette rareté (classement « valeur de collection ») */
  points: number;
}

export interface GachaOverview {
  pool: number;
  rarities: GachaRarity[];
  collectors: { userId: string; userName: string | null; unique: number; rolls: number; bestName: string; bestRarity: string }[];
  /** Classement par points de rareté */
  value: { userId: string; userName: string | null; value: number; cards: number }[];
  /** Classement des trios légendaires réunis */
  trios: { userId: string; userName: string | null; trios: number; animes: string[] }[];
  /** Paliers de collection par anime (shared/gacha.json) */
  tiers: GachaTier[];
  /** Le n°1 (couronne 👑) de chaque anime */
  animeLeaders: AnimeLeader[];
}

/** Palier de collection par anime (Bronze, Argent, Or, Diamant) ; values : seuil et bonus réglés (infos du serveur) */
export interface GachaTier {
  key: string;
  emoji: string;
  label: string;
  labelEn: string;
  title: string;
  titleEn: string;
  values?: Record<string, number>;
}

export interface AnimeLeader {
  anime: string;
  userId: string;
  userName: string | null;
  count: number;
  tier: string | null;
}

/** « Infos du serveur » (lecture seule, pour les membres) : une section vaut null si son module est désactivé */
export interface ServerInfo {
  guild: { id: string; name: string; icon: string | null };
  gacha: {
    rules: { rollsPerCooldown: number; cooldownMinutes: number; claimCooldownMinutes: number };
    rarities: (GachaRarity & { xp: number })[];
    collectors: GachaOverview['collectors'];
    value: GachaOverview['value'];
    trios: GachaOverview['trios'];
    tiers: GachaTier[];
    animeLeaders: AnimeLeader[];
  } | null;
  shop: {
    currency: { name: string; emoji: string } | null;
    richest: { userId: string; userName: string | null; balance: number }[];
    coins: number;
    holders: number;
    items: { id: number; kind: ItemKind; name: string; description: string; price: number; stock: number | null; emoji: string | null }[];
  } | null;
  levelRoles: { level: number; name: string; color: string | null }[] | null;
  /** godIop, godCra… : bonus en % */
  gods: Record<string, number> | null;
  /** Quêtes du jour et de la semaine avec l'avancée du membre connecté ; unavailable : le bot ne répond pas */
  quests: ServerQuests | { unavailable: true } | null;
}

export interface ServerQuests {
  rewards: { dailyCoins: number; dailyXp: number; weeklyCoins: number; weeklyXp: number; bonusCoins: number };
  periods: {
    scope: 'daily' | 'weekly';
    endsAt: string;
    quests: { key: string; emoji: string; target: number; progress: number; done: boolean; label: { fr: string; en: string } }[];
  }[];
}

/** Une vente du marché gacha */
export interface MarketSale {
  characterId: number;
  sellerId: string;
  sellerName: string | null;
  price: number;
  listedAt: string;
  name: string;
  anime: string | null;
  image: string | null;
  rarity: string;
  /** C'est ma vente (bouton Retirer au lieu d'Acheter) */
  mine: boolean;
}

/** Marché gacha d'un serveur (/market/:guildId) */
export interface Market {
  guild: { id: string; name: string; icon: string | null };
  rarities: GachaRarity[];
  enabled: boolean;
  /** null : module Économie désactivé, pas de marché */
  currency: Currency | null;
  balance: number;
  sales: MarketSale[];
  /** Mes persos pas encore en vente */
  cards: { characterId: number; name: string; anime: string | null; rarity: string }[];
}

/** Activité du serveur (onglet Statistiques), dans le fuseau du navigateur. */
export interface ServerStats {
  timeZone: string;
  days: { day: string; messages: number; voiceMinutes: number; joins: number; leaves: number }[];
  hours: { hour: number; messages: number; voiceMinutes: number }[];
}

export interface PublicCard {
  id: number;
  name: string;
  anime: string | null;
  image: string | null;
  rarity: string;
  popularityRank: number;
  copies: number;
}

/** Page publique d'un membre (/u/:guildId/:userId), visible sans connexion. */
export interface PublicMember {
  guild: { id: string; name: string; icon: string | null };
  member: { id: string; name: string; avatar: string };
  xp: { xp: number; level: number; rank: number } | null;
  cards: PublicCard[];
  quizWins: number;
  /** null : module Économie désactivé sur ce serveur */
  economy: (Currency & { balance: number; rank: number | null }) | null;
  /** Badges achetés à la boutique */
  badges: { emoji: string; name: string }[];
  rarities: GachaRarity[];
  /** Paliers de collection par anime (Bronze…Diamant) */
  tiers: GachaTier[];
  /** Sa collection par anime, les plus fournis d'abord */
  animes: PublicAnime[];
}

/** Un anime de la collection d'un membre : affiche et trio légendaire (cache AniList du bot). */
export interface PublicAnime {
  anime: string;
  count: number;
  cover: string | null;
  /** Bonus du trio déjà gagné */
  trioDone: boolean;
  /** Les 3 persos les plus populaires : à lui (mine), à un autre (owner : son nom) ou libres */
  trio: { id: number; name: string; image: string | null; mine: boolean; owner: string | null }[];
  /** Palier de collection sur cet anime (bronze, silver…), null : aucun */
  tier: string | null;
  /** n°1 du serveur sur cet anime */
  crown: boolean;
}

/** Monnaie du serveur (module Économie) */
export interface Currency {
  name: string;
  emoji: string;
}

export interface MemberServer {
  id: string;
  name: string;
  icon: string | null;
}

/** Ligne de la liste des membres d'un serveur (/members/:guildId). */
export interface MemberRow {
  id: string;
  name: string;
  username: string;
  avatar: string;
  level: number;
  xp: number;
  rank: number | null;
  cards: number;
  quizWins: number;
  /** null : module Économie désactivé */
  coins: number | null;
}

export interface MemberList {
  guild: MemberServer;
  publicProfiles: boolean;
  currency: Currency | null;
  total: number;
  members: MemberRow[];
}

/** Article de la boutique (acheté avec /boutique sur Discord) */
export type ItemKind =
  | 'xp_boost' | 'xp_pack' | 'gacha' | 'streak_shield' | 'color' | 'crime' | 'mystery_box' | 'gacha_pack'
  | 'coin_boost' | 'daily_double' | 'badge' | 'golden_poster' | 'wheel_spin' | 'double_win';

export interface ShopItem {
  id: number;
  kind: ItemKind;
  name: string;
  description: string;
  price: number;
  roleId: string | null;
  durationHours: number | null;
  /** xp_boost : multiplicateur en % (200 = ×2) ; xp_pack : XP donnée ; wheel_spin, double_win : nombre */
  amount: number | null;
  /** gacha : rareté minimum */
  rarity: string | null;
  /** badge : l'emoji affiché */
  emoji: string | null;
  stock: number | null;
  enabled: boolean;
}

export interface EconomyOptions {
  currencyName: string;
  currencyEmoji: string;
  dailyAmount: number;
  streakBonus: number;
  streakMax: number;
  hangmanWin: number;
  rpsWin: number;
  quizWin: number;
  quizSpeedBonus: number;
  emojiWin: number;
  anagramWin: number;
  spellWin: number;
  draftWin: number;
  blindtestPoint: number;
  levelUpCoins: number;
  gameDailyCap: number;
  maxBet: number;
  blackjackBonus: number;
  slotsJackpot: number;
  slotsPair: number;
  higherLowerEdge: number;
  gachaSkipPrice: number;
  gachaPremiumPrice: number;
  wheelCoins: number;
  wheelJackpot: number;
  chestEveryMinutes: number;
  /** Salons où les coffres sauvages peuvent apparaître (vide : aucun coffre) */
  chestChannels: string[];
  chestCoins: number;
  chestItemChance: number;
}

export interface EconomyOverview {
  items: ShopItem[];
  maxItems: number;
  richest: { userId: string; userName: string | null; balance: number }[];
  coins: number;
  holders: number;
  purchases: {
    userId: string;
    userName: string | null;
    item: string;
    price: number;
    createdAt: string;
    expiresAt: string | null;
    ended: boolean;
  }[];
}

/** Emoji du serveur (<:nom:id>) → son image ; null pour un emoji normal. */
export function customEmojiUrl(emoji: string): string | null {
  const match = /^<(a?):\w+:(\d+)>$/.exec(emoji.trim());
  return match ? `https://cdn.discordapp.com/emojis/${match[2]}.${match[1] ? 'gif' : 'png'}?size=48` : null;
}

/** /draft à l'aveugle : une stat (Force, Vitesse…) et un perso avec ses stats de 1 à 10 */
export interface DraftStat {
  key: string;
  emoji: string;
  fr: string;
  en: string;
}

export interface DraftCharacter {
  id: number;
  name: string;
  anime: string | null;
  image: string | null;
  rarity: string;
  stats: Record<string, number>;
  base: boolean;
  changed: boolean;
  removed: boolean;
}

export type DraftSearchResult = Pick<DraftCharacter, 'id' | 'name' | 'anime' | 'image'>;

export interface DraftRarity {
  key: string;
  label: string;
  labelEn: string;
  emoji: string;
}
