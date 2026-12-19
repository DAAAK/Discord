import { Component, computed, effect, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { ModuleInfo } from '../../../core/models';

/** Onglet Général : modules, salons, permissions du bot, retirer le bot. */
@Component({
  selector: 'app-server-general',
  templateUrl: './general.html',
  styleUrl: './general.scss',
})
export class GeneralTab {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  protected readonly store = inject(GuildStore);

  protected readonly error = signal<string | null>(null);

  // Formulaire
  protected readonly modules = signal<Set<string>>(new Set());
  protected readonly channels = signal<Record<string, string>>({});
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);

  protected readonly missing = computed(
    () => this.store.details()?.permissions.filter((p) => p.status === 'missing') ?? [],
  );

  constructor() {
    // Remplit le formulaire à chaque (re)chargement du serveur.
    effect(() => {
      const details = this.store.details();
      const catalog = this.store.catalog();
      if (!details || !catalog) return;

      // Jamais configuré : le bot considère tous les modules comme actifs.
      this.modules.set(new Set(details.settings?.modules ?? catalog.modules.map((m) => m.key)));
      this.channels.set({ ...(details.settings?.channels ?? {}) });
    });
  }

  protected toggle(key: string): void {
    const next = new Set(this.modules());
    if (next.has(key)) {
      next.delete(key);
    } else {
      next.add(key);
    }
    this.modules.set(next);
    this.saved.set(false);
  }

  protected setChannel(key: string, channelId: string): void {
    this.channels.set({ ...this.channels(), [key]: channelId });
    this.saved.set(false);
  }

  protected permissionLabels(module: ModuleInfo): string {
    const permissions = this.store.catalog()?.permissions ?? {};
    return module.permissions.map((name) => permissions[name]?.label ?? name).join(', ');
  }

  async save(): Promise<void> {
    this.saving.set(true);
    this.error.set(null);

    try {
      await this.api.saveSettings(this.store.id(), { modules: [...this.modules()], channels: this.channels() });
      await this.store.reload();
      this.saved.set(true);
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.saving.set(false);
    }
  }

  async removeBot(): Promise<void> {
    const name = this.store.details()?.guild.name;

    if (!confirm(`Retirer le bot de « ${name} » ? Il faudra le réinviter pour le récupérer.`)) return;

    await this.api.removeBot(this.store.id());
    await this.router.navigate(['/servers']);
  }
}
