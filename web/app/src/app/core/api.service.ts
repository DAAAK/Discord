import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, catchError, firstValueFrom, of } from 'rxjs';

import {
  AuditEntry,
  BotCommand,
  Catalog,
  ContentKind,
  GuildDetails,
  GuildSettings,
  GuildSummary,
  LeaderboardMember,
  Me,
  OwnerStats,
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

  createRolePanel = (id: string, panel: { channelId: string; title: string; description: string; roleIds: string[] }) =>
    this.send(this.http.post(`/api/guilds/${id}/role-panels`, panel));
}
