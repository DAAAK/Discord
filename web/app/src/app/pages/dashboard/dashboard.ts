import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { TranslatePipe } from '../../core/i18n';
import { OwnerStats, guildIcon } from '../../core/models';
import { AuditList } from '../../shared/audit-list';

/** Tableau de bord du propriétaire du bot : tous les serveurs, commandes les plus utilisées. */
@Component({
  selector: 'app-dashboard',
  imports: [RouterLink, DecimalPipe, AuditList, TranslatePipe],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss',
})
export class DashboardPage {
  private readonly api = inject(ApiService);
  protected readonly stats = signal<OwnerStats | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly icon = guildIcon;

  protected readonly maxUses = computed(() => Math.max(1, ...(this.stats()?.topCommands.map((c) => c.uses) ?? [])));

  constructor() {
    this.api.ownerStats().then(
      (stats) => this.stats.set(stats),
      (e) => this.error.set(errorMessage(e)),
    );
  }
}
