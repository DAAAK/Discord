import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';

type KrosmozOptions = { changeDays: number; rubilax: boolean; rubilaxChance: number } & Record<string, number | boolean>;

/** Les Douze : bonus en % de chaque dieu (/dieu), lus par le bot dans services/gods.py */
export const GODS = [
  { key: 'godIop', emoji: '⚔️', name: 'Iop', power: 'Pièces au pierre-feuille-ciseaux (gain et mise gagnée contre le bot)', max: 200 },
  { key: 'godCra', emoji: '🏹', name: 'Crâ', power: 'Pièces aux quiz (perso, emoji, anagramme, devine le sort)', max: 200 },
  { key: 'godFeca', emoji: '🛡️', name: 'Féca', power: 'Plafond de pièces des jeux par jour', max: 200 },
  { key: 'godOsamodas', emoji: '🐉', name: 'Osamodas', power: 'Délai entre deux claims du gacha réduit (90 % maximum)', max: 90 },
  { key: 'godEnutrof', emoji: '💰', name: 'Enutrof', power: 'Pièces gagnées à la roue (/roue)', max: 200 },
  { key: 'godSram', emoji: '💀', name: 'Sram', power: "Pièces quand quelqu'un tire un de ses persos du gacha", max: 200 },
  { key: 'godXelor', emoji: '⏳', name: 'Xélor', power: 'Temps en plus aux quiz qu’il lance', max: 200 },
  { key: 'godEcaflip', emoji: '🎲', name: 'Ecaflip', power: 'Bénéfice au casino, pile ou face, dés et draft contre le bot', max: 100 },
  { key: 'godEniripsa', emoji: '💗', name: 'Eniripsa', power: 'Pièces du /daily', max: 200 },
  { key: 'godSadida', emoji: '🌿', name: 'Sadida', power: 'XP gagnée dans les jeux', max: 200 },
  { key: 'godSacrieur', emoji: '🩸', name: 'Sacrieur', power: 'Part des mises perdues rendue (90 % maximum)', max: 90 },
  { key: 'godPandawa', emoji: '🍶', name: 'Pandawa', power: 'Pièces du blind test', max: 200 },
];

/** Onglet Krosmoz (univers Dofus / Wakfu) : bonus des dieux (/dieu), délai pour changer de dieu, Rubilax. */
@Component({
  selector: 'app-server-krosmoz',
  imports: [FormsModule, TranslatePipe],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text | t }}</p>
    }
    @if (!enabled()) {
      <p class="panel notice">{{ "Le module Krosmoz n'est pas activé : active-le dans l'onglet Général." | t }}</p>
    }
    <div class="columns">
      <section class="panel">
        <h2>{{ '🙏 Les Douze' | t }}</h2>
        <p class="muted">{{ 'Avec /dieu, chaque membre devient disciple d’un dieu et gagne son bonus. 0 % = pas de bonus.' | t }}</p>
        <table class="list">
          <thead><tr><th>{{ 'Dieu' | t }}</th><th>{{ 'Bonus' | t }}</th><th>%</th></tr></thead>
          <tbody>
            @for (g of gods; track g.key) {
              <tr>
                <td>{{ g.emoji }} {{ g.name | t }}</td>
                <td class="muted">{{ g.power | t }}</td>
                <td><input type="number" min="0" [max]="g.max" style="width: 80px" [(ngModel)]="bonus[g.key]" /></td>
              </tr>
            }
          </tbody>
        </table>
        <label class="field">
          <span>{{ 'Délai pour changer de dieu (jours)' | t }}</span>
          <input type="number" min="0" max="365" [(ngModel)]="changeDays" />
          <small>{{ 'Le premier choix est libre. 0 = on peut changer quand on veut.' | t }}</small>
        </label>
        <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
      </section>

      <section class="panel">
        <h2>{{ '🗡️ Rubilax' | t }}</h2>
        <p class="muted">{{ 'Le Shushu enfermé dans une épée. Il répond quand quelqu’un écrit son nom (une fois toutes les 20 s par salon).' | t }}</p>
        <label class="check">
          <input type="checkbox" [(ngModel)]="rubilax" />
          <span>{{ 'Rubilax répond et commente' | t }}</span>
        </label>
        <label class="field">
          <span>{{ 'Chance de commenter une partie ratée (%)' | t }}</span>
          <input type="number" min="0" max="100" [(ngModel)]="rubilaxChance" />
          <small>{{ 'Quiz que personne ne trouve, mise perdue au casino. 0 = jamais.' | t }}</small>
        </label>
        <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
        <h2 class="spaced">{{ '🔮 Jeux du Krosmoz' | t }}</h2>
        <p class="muted">{{ '/sort (sorts de Dofus et de Wakfu) et /perso univers:Krosmoz font partie du module Jeux : leurs gains se règlent dans les onglets Économie et XP.' | t }}</p>
      </section>
    </div>
  `,
  styles: ['.spaced { margin-top: 24px; } .check { display: flex; gap: 10px; align-items: center; margin-bottom: 14px; }'],
})
export class KrosmozTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly gods = GODS;
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly enabled = computed(() => {
    const settings = this.store.details()?.settings;
    return !settings || settings.modules.includes('krosmoz');
  });

  protected bonus: Record<string, number> = {};
  protected changeDays = 7;
  protected rubilax = true;
  protected rubilaxChance = 15;

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (id) void this.api.options<KrosmozOptions>(id, 'krosmoz').then((o) => this.read(o));
    });
  }

  private read(options: KrosmozOptions) {
    this.bonus = Object.fromEntries(GODS.map((g) => [g.key, Number(options[g.key])]));
    this.changeDays = options.changeDays;
    this.rubilax = options.rubilax;
    this.rubilaxChance = options.rubilaxChance;
  }

  async save() {
    try {
      const values: Record<string, number | boolean> = {
        changeDays: Number(this.changeDays),
        rubilax: this.rubilax,
        rubilaxChance: Number(this.rubilaxChance),
      };
      for (const g of GODS) values[g.key] = Number(this.bonus[g.key]);
      this.read(await this.api.saveOptions<KrosmozOptions>(this.store.id(), 'krosmoz', values));
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
