import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';

type QuestOptions = Record<string, number>;

/** Récompenses des quêtes (module « quests »), lues par le bot dans services/quests/rewards.py */
const FIELDS = [
  { key: 'dailyCoins', label: 'Pièces par quête du jour', hint: 'Module Économie actif.', max: 1000000 },
  { key: 'dailyXp', label: 'XP par quête du jour', hint: 'Module XP actif.', max: 100000 },
  { key: 'bonusCoins', label: 'Bonus des 3 quêtes du jour', hint: 'En pièces, une fois par jour quand les 3 sont faites. 0 = pas de bonus.', max: 1000000 },
  { key: 'weeklyCoins', label: 'Pièces par quête de la semaine', hint: 'Module Économie actif.', max: 1000000 },
  { key: 'weeklyXp', label: 'XP par quête de la semaine', hint: 'Module XP actif.', max: 100000 },
];

/** Onglet Quêtes : récompenses des quêtes du jour et de la semaine. */
@Component({
  selector: 'app-server-quests',
  imports: [FormsModule, TranslatePipe],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text | t }}</p>
    }
    @if (!enabled()) {
      <p class="panel notice">{{ "Le module Quêtes n'est pas activé : active-le dans l'onglet Général." | t }}</p>
    }
    <div class="columns">
      <section class="panel">
        <h2>{{ '🎯 Récompenses' | t }}</h2>
        @for (f of fields; track f.key) {
          <label class="field">
            <span>{{ f.label | t }}</span>
            <input type="number" min="0" [max]="f.max" [(ngModel)]="values[f.key]" />
            <small>{{ f.hint | t }}</small>
          </label>
        }
        <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
      </section>
      <section class="panel">
        <h2>{{ '📜 Comment ça marche' | t }}</h2>
        <p class="muted">{{ 'Chaque jour, 3 quêtes du jour ; chaque lundi, 3 quêtes de la semaine. Les mêmes pour tout le serveur, chaque membre avance de son côté (heure de Paris).' | t }}</p>
        <p class="muted">{{ 'Quêtes possibles : messages, minutes en vocal, quiz, pierre-feuille-ciseaux, pendu et draft, blind test, parties de draft, parties avec mise, tirages et nouveaux persos du gacha, perso Épique, /daily, /roue, /fusion, /echange. Seules celles des modules actifs sont tirées.' | t }}</p>
        <p class="muted">{{ 'Les membres voient leurs quêtes avec /quetes et sur la page « Infos du serveur ». Une quête finie est annoncée dans le salon des quêtes (onglet Général), sinon là où elle a été finie.' | t }}</p>
      </section>
    </div>
  `,
})
export class QuestsTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly fields = FIELDS;
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly enabled = computed(() => {
    const settings = this.store.details()?.settings;
    return !settings || settings.modules.includes('quests');
  });
  protected values: QuestOptions = {};

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (id) void this.api.options<QuestOptions>(id, 'quests').then((o) => (this.values = { ...o }));
    });
  }

  async save() {
    try {
      const values = Object.fromEntries(FIELDS.map((f) => [f.key, Number(this.values[f.key])]));
      this.values = { ...(await this.api.saveOptions<QuestOptions>(this.store.id(), 'quests', values)) };
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
