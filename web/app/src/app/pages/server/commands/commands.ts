import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { BotCommand } from '../../../core/models';

interface Section {
  key: string;
  title: string;
  enabled: boolean;
  commands: BotCommand[];
}

/** Onglet Commandes : toutes les commandes du bot, par module (lecture seule, viennent du code). */
@Component({
  selector: 'app-server-commands',
  imports: [RouterLink],
  template: `
    @if (error()) {
      <p class="badge danger">{{ error() }}</p>
    }

    <p class="muted">
      Liste tirée du code du bot, mise à jour à chaque démarrage. Le menu <code>/help</code> sur Discord affiche
      les commandes publiques des modules activés. Active ou désactive un module dans
      <a routerLink="../general">Général</a>.
    </p>

    @for (section of sections(); track section.key) {
      <section class="panel" [class.off]="!section.enabled">
        <h2>
          {{ section.title }}
          @if (!section.enabled) {
            <span class="badge warn">Module désactivé</span>
          }
        </h2>
        <table class="list">
          <tbody>
            @for (c of section.commands; track c.name) {
              <tr>
                <td class="name"><code>/{{ c.name }}</code></td>
                <td>{{ c.description }}</td>
                <td class="tag">
                  @if (c.staff) {
                    <span class="badge" title="Visible seulement par les membres qui ont la permission">🔒 Staff</span>
                  }
                </td>
              </tr>
            }
          </tbody>
        </table>
      </section>
    } @empty {
      @if (!error()) {
        <p class="muted">{{ loaded() ? 'Aucune commande : le bot doit démarrer au moins une fois avec cette version.' : 'Chargement…' }}</p>
      }
    }
  `,
  styles: `
    section { margin-bottom: 14px; }
    section.off { opacity: 0.6; }
    .name { white-space: nowrap; width: 1%; }
    .tag { text-align: right; width: 1%; white-space: nowrap; }
  `,
})
export class CommandsTab {
  private readonly api = inject(ApiService);
  private readonly store = inject(GuildStore);
  private readonly commands = signal<BotCommand[]>([]);
  protected readonly loaded = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly sections = computed<Section[]>(() => {
    const modules = this.store.catalog()?.modules ?? [];
    const settings = this.store.details()?.settings;
    const all = this.commands();
    const isOn = (key: string) => !settings || settings.modules.includes(key);

    const sections: Section[] = [
      { key: '', title: '⚙️ Configuration du bot', enabled: true, commands: all.filter((c) => c.module === null) },
      ...modules.map((m) => ({
        key: m.key,
        title: `${m.emoji} ${m.label}`,
        enabled: isOn(m.key),
        commands: all.filter((c) => c.module === m.key),
      })),
    ];
    return sections.filter((s) => s.commands.length);
  });

  constructor() {
    this.api.commands().then(
      (list) => {
        this.commands.set(list);
        this.loaded.set(true);
      },
      (e) => this.error.set(errorMessage(e)),
    );
  }
}
