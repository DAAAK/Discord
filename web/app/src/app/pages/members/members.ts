import { Component, effect, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { MemberList, MemberRow } from '../../core/models';

/** Membres d'un serveur (réservé à ses membres) : recherche, niveau, collection, pièces → leur profil. */
@Component({
  selector: 'app-members-page',
  imports: [FormsModule, RouterLink, TranslatePipe],
  template: `
    <a routerLink="/me" class="back muted">{{ '← Mes serveurs' | t }}</a>
    @if (error(); as e) {
      <p class="badge danger">{{ e | t }}</p>
    } @else if (list(); as l) {
      <div class="head">
        @if (l.guild.icon) {
          <img class="guild-icon" [src]="l.guild.icon" alt="" />
        }
        <div>
          <h1>{{ l.guild.name }}</h1>
          <span class="muted">{{ '{count} membres' | t: { count: l.total } }}</span>
        </div>
      </div>
      <div class="tools">
        <input class="search" type="search" [placeholder]="'Rechercher un membre…' | t" [ngModel]="search()" (ngModelChange)="search.set($event)" />
        @if (l.currency; as c) {
          <div class="chips">
            <button class="chip" [class.on]="sort() === 'xp'" (click)="sort.set('xp')">⭐ {{ 'Classement XP' | t }}</button>
            <button class="chip" [class.on]="sort() === 'coins'" (click)="sort.set('coins')">{{ c.emoji }} {{ 'Les plus riches' | t }}</button>
          </div>
        }
      </div>

      <div class="grid">
        @for (m of members(); track m.id) {
          <a class="panel member" [routerLink]="['/u', l.guild.id, m.id]">
            <img [src]="m.avatar" alt="" loading="lazy" />
            <div class="info">
              <strong>{{ m.name }}</strong>
              <span class="muted">
                {{ m.rank ? '#' + m.rank + ' • ' : '' }}{{ 'Niveau {level}' | t: { level: m.level } }} • 🎴 {{ m.cards }}
                @if (m.coins !== null) { • <span class="coins">{{ m.coins.toLocaleString(i18n.locale()) }}&nbsp;{{ l.currency?.emoji }}</span> }
              </span>
            </div>
          </a>
        }
      </div>
      @if (members().length < l.total) {
        <button class="btn secondary more" (click)="more()">{{ 'Voir plus' | t }}</button>
      }
    } @else {
      <p class="muted">{{ 'Chargement…' | t }}</p>
    }
  `,
  styles: `
    .back { display: inline-block; margin-bottom: 16px; text-decoration: none; }
    .head { display: flex; align-items: center; gap: 14px; margin-bottom: 16px; }
    .head h1 { margin: 0; }
    .tools { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-bottom: 16px; }
    .search { width: 100%; max-width: 360px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 10px; }
    .member { display: flex; align-items: center; gap: 12px; padding: 12px; text-decoration: none; color: var(--text); }
    .member:hover { background: var(--panel-2); }
    .member img { width: 44px; height: 44px; border-radius: 50%; }
    .info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
    .info strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .info span { font-size: 13px; }
    .coins { white-space: nowrap; }
    .more { margin-top: 16px; }
  `,
})
export class MembersPage {
  private readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  readonly guildId = input.required<string>();

  protected readonly list = signal<MemberList | null>(null);
  protected readonly members = signal<MemberRow[]>([]);
  protected readonly search = signal('');
  protected readonly sort = signal<'xp' | 'coins'>('xp');
  protected readonly error = signal<string | null>(null);
  private timer?: ReturnType<typeof setTimeout>;

  constructor() {
    // Recherche : on attend que la frappe s'arrête un instant
    effect(() => {
      const guildId = this.guildId();
      const search = this.search();
      this.sort(); // changer le tri recharge la liste
      clearTimeout(this.timer);
      this.timer = setTimeout(() => void this.load(guildId, search, 0), search ? 300 : 0);
    });
  }

  protected more(): void {
    void this.load(this.guildId(), this.search(), this.members().length);
  }

  private async load(guildId: string, search: string, offset: number): Promise<void> {
    try {
      const list = await this.api.members(guildId, search, offset, this.sort());
      this.list.set(list);
      this.members.set(offset ? [...this.members(), ...list.members] : list.members);
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }
}
