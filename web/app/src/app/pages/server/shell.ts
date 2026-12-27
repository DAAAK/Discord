import { Component, computed, effect, inject, input } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { GuildStore } from '../../core/guild-store';
import { TranslatePipe } from '../../core/i18n';
import { guildIcon } from '../../core/models';

/** Page d'un serveur : en-tête + onglets. Les onglets partagent le GuildStore. */
@Component({
  selector: 'app-server-shell',
  imports: [RouterLink, RouterLinkActive, RouterOutlet, TranslatePipe],
  providers: [GuildStore],
  templateUrl: './shell.html',
  styleUrl: './shell.scss',
})
export class ServerShell {
  protected readonly store = inject(GuildStore);
  protected readonly icon = guildIcon;

  /** :id de l'URL */
  readonly id = input.required<string>();

  private readonly allTabs = [
    { path: 'general', label: '⚙️ Général' },
    { path: 'xp', label: '⭐ XP' },
    { path: 'stats', label: '📊 Statistiques' },
    { path: 'welcome', label: '👋 Bienvenue' },
    { path: 'roles', label: '🏷️ Rôles' },
    { path: 'commands', label: '📖 Commandes' },
    { path: 'gacha', label: '🎴 Gacha' },
    { path: 'draft', label: '🃏 Draft' },
    { path: 'economy', label: '🪙 Économie' },
    { path: 'krosmoz', label: '🙏 Krosmoz' },
    { path: 'quests', label: '🎯 Quêtes' },
    { path: 'music', label: '🎵 Playlists' },
    { path: 'content', label: '🗂️ Contenu' },
    { path: 'history', label: '🕘 Historique' },
  ];

  /** L'onglet Remises à zéro n'apparaît que pour le propriétaire du serveur */
  protected readonly tabs = computed(() =>
    this.store.details()?.isGuildOwner ? [...this.allTabs, { path: 'resets', label: '🧹 Remises à zéro' }] : this.allTabs,
  );

  constructor() {
    effect(() => {
      void this.store.load(this.id());
    });
  }
}
