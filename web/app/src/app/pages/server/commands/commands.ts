import { Component, computed, effect, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { BotCommand } from '../../../core/models';

interface Section {
  key: string;
  title: string;
  emoji: string;
  enabled: boolean;
  commands: BotCommand[];
}

/** Onglet Commandes : toutes les commandes du bot, par module (lecture seule, viennent du code). */
@Component({
  selector: 'app-server-commands',
  imports: [RouterLink, TranslatePipe],
  template: `
    @if (error()) {
      <p class="badge danger">{{ error() | t }}</p>
    }

    <p class="muted">
      {{ 'Liste tirée du code du bot, mise à jour à chaque démarrage, avec les noms dans la langue du serveur. Le menu' | t }} <code>/{{ serverLanguage() === 'en' ? 'help' : 'aide' }}</code> {{ 'sur Discord affiche les commandes publiques des modules activés. Active ou désactive un module dans' | t }}
      <a routerLink="../general">{{ 'Général' | t }}</a>.
    </p>

    @for (section of sections(); track section.key) {
      <section class="panel" [class.off]="!section.enabled">
        <h2>
          {{ section.emoji }} {{ section.title | t }}
          @if (!section.enabled) {
            <span class="badge warn">{{ 'Module désactivé' | t }}</span>
          }
        </h2>
        <table class="list">
          <tbody>
            @for (c of section.commands; track c.name) {
              <tr>
                <td class="name"><code>/{{ serverLanguage() === 'en' ? c.nameEn : c.name }}</code></td>
                <td>{{ i18n.language() === 'en' ? (c.descriptionEn ?? c.description) : c.description }}</td>
                <td class="tag">
                  @if (c.staff) {
                    <span class="badge" [title]="'Visible seulement par les membres qui ont la permission' | t">{{ '🔒 Staff' | t }}</span>
                  }
                </td>
              </tr>
            }
          </tbody>
        </table>
      </section>
    } @empty {
      @if (!error()) {
        <p class="muted">{{ (loaded() ? 'Aucune commande : le bot doit démarrer au moins une fois avec cette version.' : 'Chargement…') | t }}</p>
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
  protected readonly i18n = inject(I18n);
  private readonly store = inject(GuildStore);
  private readonly commands = signal<BotCommand[]>([]);
  protected readonly loaded = signal(false);
  /** Les noms sont ceux que les membres tapent : dans la langue du serveur (Général), pas celle du site. */
  protected readonly serverLanguage = signal('fr');
  protected readonly error = signal<string | null>(null);

  protected readonly sections = computed<Section[]>(() => {
    const modules = this.store.catalog()?.modules ?? [];
    const settings = this.store.details()?.settings;
    const all = this.commands();
    const isOn = (key: string) => !settings || settings.modules.includes(key);

    const sections: Section[] = [
      { key: '', title: 'Configuration du bot', emoji: '⚙️', enabled: true, commands: all.filter((c) => c.module === null) },
      ...modules.map((m) => ({
        key: m.key,
        title: m.label,
        emoji: m.emoji,
        enabled: isOn(m.key),
        commands: all.filter((c) => c.module === m.key),
      })),
    ];
    return sections.filter((s) => s.commands.length);
  });

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (id) void this.api.options<{ language: string }>(id, 'general').then((o) => this.serverLanguage.set(o.language), () => {});
    });
    this.api.commands().then(
      (list) => {
        this.commands.set(list);
        this.loaded.set(true);
      },
      (e) => this.error.set(errorMessage(e)),
    );
  }
}
