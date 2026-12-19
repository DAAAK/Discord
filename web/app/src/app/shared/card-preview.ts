import { Component, DestroyRef, effect, inject, input, signal } from '@angular/core';

import { TranslatePipe } from '../core/i18n';

/**
 * Aperçu d'une carte (bienvenue / départ / rang / profil) générée par le bot avec TA vraie photo de profil.
 * Recalculé une demi-seconde après la dernière modification (pas à chaque touche).
 */
@Component({
  selector: 'app-card-preview',
  imports: [TranslatePipe],
  template: `
    <div class="frame" [class.loading]="loading()">
      @if (image(); as src) {
        <img [src]="src" [alt]="'Aperçu de la carte' | t" />
      } @else if (!error()) {
        <div class="placeholder muted">{{ "Génération de l'aperçu…" | t }}</div>
      }
      @if (error(); as e) {
        <p class="badge warn">{{ e | t }}</p>
      }
    </div>
  `,
  styles: `
    .frame { position: relative; background: var(--panel-2); border-radius: 8px; padding: 6px; min-height: 80px; }
    .frame.loading img { opacity: .55; }
    img { display: block; width: 100%; border-radius: 6px; transition: opacity .2s; }
    .placeholder { padding: 28px; text-align: center; }
  `,
})
export class CardPreview {
  readonly guildId = input.required<string>();
  readonly card = input.required<'welcome' | 'rank' | 'profile'>();
  readonly joining = input(true);
  readonly message = input('');
  readonly language = input<string | undefined>(undefined);

  protected readonly image = signal<string | null>(null);
  protected readonly loading = signal(false);
  protected readonly error = signal<string | null>(null);

  private timer: ReturnType<typeof setTimeout> | undefined;
  private request = 0;

  constructor() {
    effect(() => {
      const params = new URLSearchParams({ joining: this.joining() ? '1' : '0', message: this.message() });
      const language = this.language();
      if (language) params.set('language', language);
      const url = `/api/guilds/${this.guildId()}/preview/${this.card()}?${params}`;

      clearTimeout(this.timer);
      this.timer = setTimeout(() => void this.fetch(url), 500);
    });

    inject(DestroyRef).onDestroy(() => {
      clearTimeout(this.timer);
      this.replace(null);
    });
  }

  private async fetch(url: string): Promise<void> {
    const request = ++this.request;
    this.loading.set(true);

    try {
      const response = await fetch(url, { credentials: 'same-origin' });
      if (request !== this.request) return; // une demande plus récente est partie

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        this.error.set(response.status === 503 ? 'Aperçu indisponible : le bot ne répond pas.' : body.error ?? 'Aperçu impossible.');
        return;
      }

      this.error.set(null);
      this.replace(URL.createObjectURL(await response.blob()));
    } catch {
      if (request === this.request) this.error.set('Aperçu impossible (connexion).');
    } finally {
      if (request === this.request) this.loading.set(false);
    }
  }

  private replace(src: string | null): void {
    const previous = this.image();
    if (previous) URL.revokeObjectURL(previous);
    this.image.set(src);
  }
}
