import { Component, effect, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';
import { AuditEntry } from '../../../core/models';
import { AuditList } from '../../../shared/audit-list';

/** Onglet Historique : qui a changé quoi, depuis le site ou Discord. */
@Component({
  selector: 'app-server-history',
  imports: [AuditList, TranslatePipe],
  template: `
    @if (error()) {
      <p class="badge danger">{{ error() | t }}</p>
    }
    <section class="panel">
      <h2>{{ 'Derniers changements' | t }}</h2>
      @if (entries(); as list) {
        <app-audit-list [entries]="list" />
      } @else {
        <p class="muted">{{ 'Chargement…' | t }}</p>
      }
    </section>
  `,
})
export class HistoryTab {
  private readonly api = inject(ApiService);
  private readonly store = inject(GuildStore);
  protected readonly entries = signal<AuditEntry[] | null>(null);
  protected readonly error = signal<string | null>(null);

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (!id) return;
      this.api.audit(id).then(
        (list) => this.entries.set(list),
        (e) => this.error.set(errorMessage(e)),
      );
    });
  }
}
