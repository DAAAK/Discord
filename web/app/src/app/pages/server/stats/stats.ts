import { Component, computed, effect, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { ServerStats } from '../../../core/models';
import { BarChart, ChartSeries } from '../../../shared/bar-chart';

const PERIODS = [7, 30, 90, 365];

/** Onglet Statistiques : messages, vocal, arrivées et départs, heures de pointe. */
@Component({
  selector: 'app-server-stats',
  imports: [TranslatePipe, BarChart],
  template: `
    <div class="periods">
      @for (p of periods; track p) {
        <button class="btn small" [class.secondary]="days() !== p" (click)="days.set(p)">{{ '{days} jours' | t: { days: p } }}</button>
      }
    </div>

    @if (error(); as e) {
      <p class="badge danger">{{ e | t }}</p>
    } @else if (stats(); as s) {
      <div class="tiles">
        <div class="panel tile"><strong>{{ totals().messages.toLocaleString(i18n.locale()) }}</strong><span class="muted">{{ 'messages' | t }}</span></div>
        <div class="panel tile"><strong>{{ hours(totals().voiceMinutes) }}</strong><span class="muted">{{ 'en vocal' | t }}</span></div>
        <div class="panel tile"><strong class="ok">+{{ totals().joins }}</strong><span class="muted">{{ 'arrivées' | t }}</span></div>
        <div class="panel tile"><strong class="danger">−{{ totals().leaves }}</strong><span class="muted">{{ 'départs' | t }}</span></div>
      </div>

      @if (!totals().messages && !totals().voiceMinutes && !totals().joins && !totals().leaves) {
        <p class="muted">{{ "Pas encore de données : le bot compte l'activité depuis sa dernière mise à jour. Revenez dans quelques heures !" | t }}</p>
      }

      <section class="panel">
        <h2>{{ 'Messages par jour' | t }}</h2>
        <app-bar-chart [labels]="dayLabels()" [series]="[{ label: 'Messages' | t, color: '#5865f2', values: column('messages') }]" />
      </section>
      <section class="panel">
        <h2>{{ 'Temps en vocal par jour' | t }}</h2>
        <app-bar-chart [labels]="dayLabels()" [format]="hoursFormat" [series]="[{ label: 'Vocal' | t, color: '#23a55a', values: column('voiceMinutes') }]" />
      </section>
      <section class="panel">
        <h2>{{ 'Arrivées et départs' | t }}</h2>
        <app-bar-chart [labels]="dayLabels()" [series]="membersSeries()" />
      </section>
      <section class="panel">
        <h2>{{ 'Heures de pointe' | t }}</h2>
        <p class="muted">{{ 'Messages envoyés à chaque heure de la journée sur la période (fuseau : {zone}).' | t: { zone: s.timeZone } }}</p>
        <app-bar-chart [labels]="hourLabels" [series]="[{ label: 'Messages' | t, color: '#f0b232', values: hourValues() }]" />
      </section>
    } @else {
      <p class="muted">{{ 'Chargement…' | t }}</p>
    }
  `,
  styles: `
    .periods { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
    .tile { display: flex; flex-direction: column; gap: 4px; }
    .tile strong { font-size: 24px; }
    .tile .ok { color: var(--ok); }
    .tile .danger { color: var(--danger); }
    section.panel { margin-bottom: 16px; }
  `,
})
export class StatsTab {
  private readonly api = inject(ApiService);
  private readonly store = inject(GuildStore);
  protected readonly i18n = inject(I18n);
  protected readonly periods = PERIODS;
  protected readonly days = signal(30);
  protected readonly stats = signal<ServerStats | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly hourLabels = Array.from({ length: 24 }, (_, hour) => `${hour}h`);
  protected readonly hoursFormat = (minutes: number) => this.hours(minutes);

  protected readonly totals = computed(() => {
    const days = this.stats()?.days ?? [];
    const sum = (key: 'messages' | 'voiceMinutes' | 'joins' | 'leaves') => days.reduce((total, d) => total + d[key], 0);
    return { messages: sum('messages'), voiceMinutes: sum('voiceMinutes'), joins: sum('joins'), leaves: sum('leaves') };
  });

  protected readonly dayLabels = computed(() =>
    (this.stats()?.days ?? []).map((d) =>
      new Date(`${d.day}T12:00:00`).toLocaleDateString(this.i18n.locale(), { day: 'numeric', month: 'short' }),
    ),
  );

  protected readonly hourValues = computed(() => (this.stats()?.hours ?? []).map((h) => h.messages));

  protected readonly membersSeries = computed<ChartSeries[]>(() => [
    { label: this.i18n.t('Arrivées'), color: '#23a55a', values: this.column('joins') },
    { label: this.i18n.t('Départs'), color: '#da373c', values: this.column('leaves') },
  ]);

  constructor() {
    effect(() => {
      const id = this.store.id();
      const days = this.days();
      if (!id) return;
      this.error.set(null);
      this.api.stats(id, days).then(
        (stats) => this.stats.set(stats),
        (error) => this.error.set(errorMessage(error)),
      );
    });
  }

  protected column(key: 'messages' | 'voiceMinutes' | 'joins' | 'leaves'): number[] {
    return (this.stats()?.days ?? []).map((d) => d[key]);
  }

  protected hours(minutes: number): string {
    return minutes < 60 ? `${minutes} min` : `${(minutes / 60).toLocaleString(this.i18n.locale(), { maximumFractionDigits: 1 })} h`;
  }
}
