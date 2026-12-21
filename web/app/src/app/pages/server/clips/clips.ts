import { Component, computed, effect, inject, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';
import { ClipsPage } from '../../clips/clips';

/**
 * Onglet Clips : activer le module, choisir le salon des clips, les limites,
 * et poster un clip Medal directement (le même lecteur que la page membre).
 */
@Component({
  selector: 'app-server-clips',
  imports: [ClipsPage, TranslatePipe],
  templateUrl: './clips.html',
  styleUrl: './clips.scss',
})
export class ClipsTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);

  protected readonly limits = signal({ maxSeconds: 60, dailyLimit: 5 });
  protected readonly saved = signal(false);
  protected readonly error = signal<string | null>(null);
  /** Augmenté après chaque enregistrement : le lecteur relit salon et limites. */
  protected readonly refresh = signal(0);

  /** Jamais configuré : le bot considère tous les modules comme actifs. */
  private readonly settings = computed(() => {
    const details = this.store.details();
    const catalog = this.store.catalog();
    return details?.settings ?? { modules: catalog?.modules.map((m) => m.key) ?? [], channels: {} };
  });
  protected readonly enabled = computed(() => this.settings().modules.includes('clips'));
  protected readonly channel = computed(() => this.settings().channels['clips'] ?? '');

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (!id) return;
      void this.api.options<{ maxSeconds: number; dailyLimit: number }>(id, 'clips').then((o) => this.limits.set(o));
    });
  }

  /** La case et le salon s'enregistrent tout de suite (même réglage que l'onglet Général). */
  async setEnabled(on: boolean): Promise<void> {
    const modules = this.settings().modules.filter((key) => key !== 'clips');
    await this.saveSettings(on ? [...modules, 'clips'] : modules, this.settings().channels);
  }

  async setChannel(channelId: string): Promise<void> {
    await this.saveSettings(this.settings().modules, { ...this.settings().channels, clips: channelId });
  }

  async saveLimit(field: 'maxSeconds' | 'dailyLimit', value: number): Promise<void> {
    await this.run(async () => {
      this.limits.set(await this.api.saveOptions(this.store.id(), 'clips', { ...this.limits(), [field]: value }));
    });
  }

  private async saveSettings(modules: string[], channels: Record<string, string>): Promise<void> {
    await this.run(async () => {
      await this.api.saveSettings(this.store.id(), { modules, channels });
      await this.store.reload();
    });
  }

  private async run(action: () => Promise<void>): Promise<void> {
    this.error.set(null);
    this.saved.set(false);
    try {
      await action();
      this.saved.set(true);
      this.refresh.update((n) => n + 1);
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }
}
