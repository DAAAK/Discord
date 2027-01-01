import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, catchError, firstValueFrom, of } from 'rxjs';

import {
  AuditEntry,
  BestCards,
  BestSearch,
  BotCommand,
  BotStatus,
  Catalog,
  ContentKind,
  DraftCharacter,
  DraftRarity,
  DraftSearchResult,
  DraftStat,
  EconomyOverview,
  GachaOverview,
  GuildDetails,
  GuildSettings,
  GuildSummary,
  LeaderboardMember,
  Market,
  Me,
  MemberList,
  MemberServer,
  OwnerStats,
  Playlist,
  PublicMember,
  ServerInfo,
  ServerStats,
  ShopItem,
  Track,
} from './models';

/** Message d'erreur lisible renvoyé par l'API ({ error: "..." }). */
export function errorMessage(error: unknown): string {
  return error instanceof HttpErrorResponse && typeof error.error?.error === 'string'
    ? error.error.error
    : 'Une erreur est survenue.';
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  /** Utilisateur connecté (null : pas connecté, undefined : pas encore vérifié). */
  readonly me = signal<Me | null | undefined>(undefined);

  private get<T>(url: string) {
    return firstValueFrom(this.http.get<T>(url));
  }

  private send<T>(request: Observable<T>) {
    return firstValueFrom(request);
  }

  async loadMe(): Promise<Me | null> {
    const me = await firstValueFrom(this.http.get<Me>('/api/auth/me').pipe(catchError(() => of(null))));
    this.me.set(me);
    return me;
  }

  login(): void {
    window.location.href = '/api/auth/login';
  }

  async logout(): Promise<void> {
    await this.send(this.http.post('/api/auth/logout', {}));
    this.me.set(null);
  }

  catalog = () => this.get<Catalog>('/api/catalog');
  guilds = () => this.get<{ guilds: GuildSummary[]; isOwner: boolean }>('/api/guilds');
  guild = (id: string) => this.get<GuildDetails>(`/api/guilds/${id}`);
  commands = () => this.get<BotCommand[]>('/api/commands');
  ownerStats = () => this.get<OwnerStats>('/api/owner/stats');
  audit = (id: string) => this.get<AuditEntry[]>(`/api/guilds/${id}/audit`);

  saveSettings = (id: string, settings: GuildSettings) =>
    this.send(this.http.put<GuildSettings>(`/api/guilds/${id}/settings`, settings));

  removeBot = (id: string) => this.send(this.http.delete<void>(`/api/guilds/${id}/bot`));

  // Réglages des modules (xp, welcome)
  options = <T>(id: string, module: string) => this.get<T>(`/api/guilds/${id}/options/${module}`);
  saveOptions = <T>(id: string, module: string, value: Partial<T>) =>
    this.send(this.http.put<T>(`/api/guilds/${id}/options/${module}`, value));

  // Gacha : raretés et meilleurs collectionneurs
  gacha = (id: string) => this.get<GachaOverview>(`/api/guilds/${id}/gacha`);

  // Draft à l'aveugle : persos et stats du serveur, recherche AniList pour en ajouter
  draft = (id: string) => this.get<{ stats: DraftStat[]; rarities: DraftRarity[]; characters: DraftCharacter[] }>(`/api/guilds/${id}/draft`);
  searchDraft = (id: string, q: string) =>
    this.get<DraftSearchResult[]>(`/api/guilds/${id}/draft/search?q=${encodeURIComponent(q)}`);
  saveDraftCharacter = (id: string, character: Partial<DraftCharacter> & { id: number }) =>
    this.send(this.http.put<DraftCharacter>(`/api/guilds/${id}/draft/${character.id}`, character));
  resetDraftCharacter = (id: string, characterId: number) =>
    this.send(this.http.delete<void>(`/api/guilds/${id}/draft/${characterId}`));

  // Économie : boutique, plus riches, derniers achats
  economy = (id: string) => this.get<EconomyOverview>(`/api/guilds/${id}/economy`);
  createShopItem = (id: string, item: Omit<ShopItem, 'id'>) =>
    this.send(this.http.post<ShopItem>(`/api/guilds/${id}/economy/items`, item));
  updateShopItem = (id: string, itemId: number, item: Omit<ShopItem, 'id'>) =>
    this.send(this.http.put<ShopItem>(`/api/guilds/${id}/economy/items/${itemId}`, item));
  deleteShopItem = (id: string, itemId: number) =>
    this.send(this.http.delete<void>(`/api/guilds/${id}/economy/items/${itemId}`));
  setBalance = (id: string, userId: string, balance: number) =>
    this.send(this.http.put<{ before: number; balance: number }>(`/api/guilds/${id}/economy/balance`, { userId, balance }));

  // Remises à zéro (propriétaire du serveur) : un membre, ou tout le serveur (userId null)
  reset = (id: string, kind: 'xp' | 'economy' | 'gacha' | 'timers', userId: string | null) =>
    this.send(this.http.post<{ count: number }>(`/api/guilds/${id}/resets/${kind}`, { userId }));

  // Statistiques du serveur, dans le fuseau du navigateur
  stats = (id: string, days: number) =>
    this.get<ServerStats>(
      `/api/guilds/${id}/stats?days=${days}&tz=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)}`,
    );

  // Page publique d'un membre (sans connexion)
  publicMember = (guildId: string, userId: string) => this.get<PublicMember>(`/api/public/members/${guildId}/${userId}`);

  // Espace membre : mes serveurs, et la liste des membres de chacun
  myServers = () => this.get<MemberServer[]>('/api/members');
  // Marché gacha : ventes, vendre, retirer, acheter (le bot fait l'échange et l'annonce sur Discord)
  market = (guildId: string) => this.get<Market>(`/api/market/${guildId}`);
  bestCards = (guildId: string, page: number) => this.get<BestCards>(`/api/market/${guildId}/best?page=${page}`);
  serverInfo = (guildId: string) => this.get<ServerInfo>(`/api/info/${guildId}`);
  bestSearch = (guildId: string, q: string) =>
    this.get<BestSearch>(`/api/market/${guildId}/search?q=${encodeURIComponent(q)}`);
  marketAction = (guildId: string, action: 'sell' | 'cancel' | 'buy', character: number, price = 0) =>
    this.send(this.http.post<{ ok: boolean }>(`/api/market/${guildId}/${action}`, { character, price }));
  members = (guildId: string, search: string, offset: number, sort: 'xp' | 'coins' = 'xp') =>
    this.get<MemberList>(`/api/members/${guildId}?search=${encodeURIComponent(search)}&offset=${offset}&sort=${sort}`);

  // XP et récompenses de niveau
  leaderboard = (id: string, search: string, offset: number) =>
    this.get<{ total: number; members: LeaderboardMember[] }>(
      `/api/guilds/${id}/xp?search=${encodeURIComponent(search)}&offset=${offset}`,
    );
  setXp = (id: string, userId: string, xp: number) => this.send(this.http.put(`/api/guilds/${id}/xp/${userId}`, { xp }));
  levelRoles = (id: string) => this.get<{ level: number; roleId: string }[]>(`/api/guilds/${id}/level-roles`);
  setLevelRole = (id: string, level: number, roleId: string) =>
    this.send(this.http.put(`/api/guilds/${id}/level-roles/${level}`, { roleId }));
  deleteLevelRole = (id: string, level: number) => this.send(this.http.delete(`/api/guilds/${id}/level-roles/${level}`));

  // Contenu : GIFs, webtoons, streamers
  content = <T>(id: string, kind: ContentKind) => this.get<T[]>(`/api/guilds/${id}/content/${kind}`);
  createContent = (id: string, kind: ContentKind, value: object) =>
    this.send(this.http.post(`/api/guilds/${id}/content/${kind}`, value));
  updateContent = (id: string, kind: ContentKind, key: string, value: object) =>
    this.send(this.http.put(`/api/guilds/${id}/content/${kind}/${encodeURIComponent(key)}`, value));
  deleteContent = (id: string, kind: ContentKind, key: string) =>
    this.send(this.http.delete(`/api/guilds/${id}/content/${kind}/${encodeURIComponent(key)}`));

  // Statut public du bot
  status = () => this.get<BotStatus>('/api/status');

  // Playlists (les mêmes que /playlist-* sur Discord)
  playlists = (id: string) => this.get<Playlist[]>(`/api/guilds/${id}/playlists`);
  createPlaylist = (id: string, name: string) =>
    this.send(this.http.post<{ id: string; name: string }>(`/api/guilds/${id}/playlists`, { name }));
  renamePlaylist = (id: string, playlistId: string, name: string) =>
    this.send(this.http.patch(`/api/guilds/${id}/playlists/${playlistId}`, { name }));
  deletePlaylist = (id: string, playlistId: string) =>
    this.send(this.http.delete(`/api/guilds/${id}/playlists/${playlistId}`));
  tracks = (id: string, playlistId: string) => this.get<Track[]>(`/api/guilds/${id}/playlists/${playlistId}/tracks`);
  addTrack = (id: string, playlistId: string, track: Track) =>
    this.send(this.http.post<Track[]>(`/api/guilds/${id}/playlists/${playlistId}/tracks`, track));
  removeTrack = (id: string, playlistId: string, trackId: string) =>
    this.send(this.http.delete<Track[]>(`/api/guilds/${id}/playlists/${playlistId}/tracks/${trackId}`));
  reorderTracks = (id: string, playlistId: string, trackIds: string[]) =>
    this.send(this.http.put<Track[]>(`/api/guilds/${id}/playlists/${playlistId}/order`, { trackIds }));
  importPlaylist = (id: string, playlistId: string, url: string) =>
    this.send(
      this.http.post<{ added: number; skipped: number; source: string; tracks: Track[] }>(
        `/api/guilds/${id}/playlists/${playlistId}/import`,
        { url },
      ),
    );
  searchMusic = (id: string, query: string) =>
    this.get<Track[]>(`/api/guilds/${id}/music/search?q=${encodeURIComponent(query)}`);

  createRolePanel = (id: string, panel: { channelId: string; title: string; description: string; roleIds: string[] }) =>
    this.send(this.http.post(`/api/guilds/${id}/role-panels`, panel));
}
