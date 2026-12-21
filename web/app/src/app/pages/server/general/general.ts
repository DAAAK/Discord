import { Component, computed, effect, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { ModuleInfo } from '../../../core/models';

/** Onglet Général : modules, salons, permissions du bot, retirer le bot. */
@Component({
  selector: 'app-server-general',
  imports: [TranslatePipe],
  templateUrl: './general.html',
  styleUrl: './general.scss',
})
export class GeneralTab {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly i18n = inject(I18n);
  protected readonly store = inject(GuildStore);

  protected readonly error = signal<string | null>(null);

  // Formulaire
  protected readonly modules = signal<Set<string>>(new Set());
  protected readonly channels = signal<Record<string, string>>({});
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);

  // Langue du bot sur ce serveur (messages, cartes, menu d'aide)
  protected readonly language = signal('fr');
  protected readonly languageSaved = signal(false);
  protected readonly publicProfiles = signal(true);
  protected readonly publicSaved = signal(false);
  // Limites des clips Medal (enregistrées tout de suite, comme la langue)
  protected readonly clipLimits = signal({ maxSeconds: 60, dailyLimit: 5 });
  protected readonly clipLimitsSaved = signal(false);
  protected readonly languages = computed(() => Object.entries(this.store.catalog()?.languages ?? { fr: 'Français' }));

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

    effect(() => {
      const id = this.store.id();
      if (!id) return;
      void this.api.options<{ language: string; publicProfiles?: boolean }>(id, 'general').then((o) => {
        this.language.set(o.language);
        this.publicProfiles.set(o.publicProfiles !== false);
      });
      void this.api.options<{ maxSeconds: number; dailyLimit: number }>(id, 'clips').then((o) => this.clipLimits.set(o));
    });
  }

  async saveClipLimit(field: 'maxSeconds' | 'dailyLimit', value: number): Promise<void> {
    this.error.set(null);
    this.clipLimitsSaved.set(false);

    try {
      const limits = { ...this.clipLimits(), [field]: value };
      this.clipLimits.set(await this.api.saveOptions(this.store.id(), 'clips', limits));
      this.clipLimitsSaved.set(true);
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }

  async saveLanguage(language: string): Promise<void> {
    this.error.set(null);
    this.languageSaved.set(false);

    try {
      const saved = await this.api.saveOptions<{ language: string }>(this.store.id(), 'general', { language });
      this.language.set(saved.language);
      this.languageSaved.set(true);
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }

  /** Pages publiques des membres (lien « Voir ma page » sous /profile). */
  async savePublicProfiles(publicProfiles: boolean): Promise<void> {
    this.error.set(null);
    this.publicSaved.set(false);

    try {
      const saved = await this.api.saveOptions<{ publicProfiles: boolean }>(this.store.id(), 'general', { publicProfiles });
      this.publicProfiles.set(saved.publicProfiles);
      this.publicSaved.set(true);
    } catch (error) {
      this.error.set(errorMessage(error));
    }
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
    return module.permissions.map((name) => this.i18n.t(permissions[name]?.label ?? name)).join(', ');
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

    if (!confirm(this.i18n.t('Retirer le bot de « {name} » ? Il faudra le réinviter pour le récupérer.', { name: name ?? '' }))) return;

    await this.api.removeBot(this.store.id());
    await this.router.navigate(['/servers']);
  }
}
