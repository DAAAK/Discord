import { Injectable, inject, signal } from '@angular/core';

import { ApiService } from './api.service';
import { Catalog, GuildDetails } from './models';

/** Serveur ouvert : chargé une fois par la page, partagé par tous ses onglets. */
@Injectable()
export class GuildStore {
  private readonly api = inject(ApiService);

  readonly id = signal('');
  readonly details = signal<GuildDetails | null>(null);
  readonly catalog = signal<Catalog | null>(null);
  readonly error = signal<string | null>(null);

  async load(id: string): Promise<void> {
    this.id.set(id);
    this.error.set(null);

    try {
      const [details, catalog] = await Promise.all([this.api.guild(id), this.catalog() ?? this.api.catalog()]);
      this.details.set(details);
      this.catalog.set(catalog);
    } catch {
      this.error.set("Impossible de charger ce serveur (le bot n'y est peut-être plus).");
    }
  }

  reload = () => this.load(this.id());
}
