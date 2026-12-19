import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';
import { CardPreview } from '../../../shared/card-preview';
import { LeaderboardMember, roleColor } from '../../../core/models';

interface XpOptions {
  xpPerMessage: number;
  cooldownSeconds: number;
  ignoredChannels: string[];
  levelUpMessage: string;
  stackRoles: boolean;
  publicLeaderboard: boolean;
}

/** Onglet XP : réglages, récompenses de niveau, classement. */
@Component({
  selector: 'app-server-xp',
  imports: [FormsModule, CardPreview, TranslatePipe],
  templateUrl: './xp.html',
})
export class XpTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly roleColor = roleColor;

  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly options = signal<XpOptions | null>(null);

  protected readonly levelRoles = signal<{ level: number; roleId: string }[]>([]);
  protected newLevel = 5;
  protected newRoleId = '';

  protected readonly members = signal<LeaderboardMember[]>([]);
  protected readonly total = signal(0);
  protected readonly offset = signal(0);
  protected search = '';
  protected readonly editing = signal<Record<string, number>>({});

  protected readonly assignableRoles = computed(() => this.store.details()?.roles.filter((r) => r.assignable) ?? []);
  protected readonly roleById = computed(() => new Map(this.store.details()?.roles.map((r) => [r.id, r]) ?? []));

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (!id) return;
      void this.api.options<XpOptions>(id, 'xp').then((options) => this.options.set(options));
      void this.loadLevelRoles();
      void this.loadMembers();
    });
  }

  /** Adresse de la page publique du classement */
  protected publicUrl(): string {
    return `${location.origin}/leaderboard/${this.store.id()}`;
  }

  async copyPublicUrl() {
    await navigator.clipboard.writeText(this.publicUrl());
    this.flash(true, 'Lien copié.');
  }

  private flash(ok: boolean, text: string) {
    this.message.set({ ok, text });
  }

  protected toggleIgnored(id: string) {
    const options = this.options();
    if (!options) return;
    const list = options.ignoredChannels;
    this.options.set({ ...options, ignoredChannels: list.includes(id) ? list.filter((c) => c !== id) : [...list, id] });
  }

  async saveOptions() {
    try {
      this.options.set(await this.api.saveOptions(this.store.id(), 'xp', this.options()!));
      this.flash(true, 'Réglages enregistrés : le bot les applique tout de suite.');
    } catch (error) {
      this.flash(false, errorMessage(error));
    }
  }

  async loadLevelRoles() {
    this.levelRoles.set(await this.api.levelRoles(this.store.id()));
  }

  async addLevelRole() {
    try {
      await this.api.setLevelRole(this.store.id(), this.newLevel, this.newRoleId);
      await this.loadLevelRoles();
      this.newRoleId = '';
    } catch (error) {
      this.flash(false, errorMessage(error));
    }
  }

  async removeLevelRole(level: number) {
    await this.api.deleteLevelRole(this.store.id(), level);
    await this.loadLevelRoles();
  }

  async loadMembers(offset = this.offset()) {
    const page = await this.api.leaderboard(this.store.id(), this.search, offset);
    this.members.set(page.members);
    this.total.set(page.total);
    this.offset.set(offset);
  }

  protected startEdit(member: LeaderboardMember) {
    this.editing.set({ ...this.editing(), [member.userId]: member.xp });
  }

  async saveXp(member: LeaderboardMember) {
    try {
      await this.api.setXp(this.store.id(), member.userId, Number(this.editing()[member.userId]));
      const { [member.userId]: _, ...rest } = this.editing();
      this.editing.set(rest);
      await this.loadMembers();
    } catch (error) {
      this.flash(false, errorMessage(error));
    }
  }
}
