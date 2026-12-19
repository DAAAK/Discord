import { Component, DestroyRef, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { BotStatus } from '../../core/models';

/** Page publique : le bot est-il en ligne ? Rafraîchie toute seule toutes les 15 secondes. */
@Component({
  selector: 'app-status',
  imports: [TranslatePipe],
  template: `
    <h1>{{ 'Statut du bot' | t }}</h1>

    @if (status(); as s) {
      <section class="panel hero" [class.up]="s.online" [class.down]="!s.online">
        <span class="dot"></span>
        <div>
          <strong>{{ (s.online ? 'En ligne' : s.reachable ? 'En cours de démarrage' : 'Hors ligne') | t }}</strong>
          @if (!s.reachable) {
            <p class="muted">{{ (s.error ?? 'Le bot ne répond pas.') | t }}</p>
          }
        </div>
      </section>

      @if (s.reachable) {
        <div class="grid">
          <div class="panel stat"><span class="muted">{{ 'Latence' | t }}</span><strong>{{ s.latencyMs ?? '—' }} ms</strong></div>
          <div class="panel stat"><span class="muted">{{ 'En ligne depuis' | t }}</span><strong>{{ uptime(s.uptimeSeconds ?? 0) }}</strong></div>
          <div class="panel stat"><span class="muted">{{ 'Serveurs' | t }}</span><strong>{{ s.guilds }}</strong></div>
          <div class="panel stat"><span class="muted">{{ 'Membres' | t }}</span><strong>{{ s.members }}</strong></div>
          <div class="panel stat"><span class="muted">{{ 'Salons vocaux' | t }}</span><strong>{{ s.voiceConnections }}</strong></div>
          <div class="panel stat"><span class="muted">{{ 'Version' | t }}</span><strong>{{ s.version ?? ('locale' | t) }}</strong></div>
        </div>
      }
      <p class="muted small">{{ 'Mis à jour à {time} · actualisation automatique.' | t: { time: checkedAt() } }}</p>
    } @else {
      <p class="muted">{{ 'Chargement…' | t }}</p>
    }
  `,
  styles: `
    :host { display: block; max-width: 860px; margin: 0 auto; }
    .hero { display: flex; align-items: center; gap: 16px; font-size: 20px; margin-bottom: 20px; }
    .hero p { margin: 4px 0 0; font-size: 14px; }
    .dot { width: 16px; height: 16px; border-radius: 50%; background: var(--warn); flex: none; }
    .up .dot { background: var(--ok); box-shadow: 0 0 0 6px color-mix(in srgb, var(--ok) 25%, transparent); }
    .down .dot { background: var(--danger); }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 14px; }
    .stat { display: flex; flex-direction: column; gap: 4px; }
    .stat strong { font-size: 24px; }
    .small { font-size: 13px; margin-top: 16px; }
  `,
})
export class StatusPage {
  private readonly api = inject(ApiService);
  private readonly i18n = inject(I18n);
  protected readonly status = signal<BotStatus | null>(null);
  protected readonly checkedAt = signal('');

  constructor() {
    void this.refresh();
    const timer = setInterval(() => void this.refresh(), 15_000);
    inject(DestroyRef).onDestroy(() => clearInterval(timer));
  }

  private async refresh(): Promise<void> {
    try {
      this.status.set(await this.api.status());
    } catch (error) {
      this.status.set({ reachable: false, online: false, error: this.i18n.t('Le site ne répond pas : {error}', { error: this.i18n.t(errorMessage(error)) }) });
    }
    this.checkedAt.set(new Date().toLocaleTimeString(this.i18n.locale()));
  }

  protected uptime(seconds: number): string {
    const days = Math.floor(seconds / 86_400);
    const hours = Math.floor((seconds % 86_400) / 3_600);
    const minutes = Math.floor((seconds % 3_600) / 60);
    if (days) return this.i18n.t('{days} j {hours} h', { days, hours });
    if (hours) return this.i18n.t('{hours} h {minutes} min', { hours, minutes });
    return `${minutes} min`;
  }
}
