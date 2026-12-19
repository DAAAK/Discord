import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';

interface WelcomeOptions {
  joinMessage: string;
  leaveMessage: string;
  sendImage: boolean;
  leaveEnabled: boolean;
}

/** Onglet Bienvenue : textes d'arrivée / départ et image. */
@Component({
  selector: 'app-server-welcome',
  imports: [FormsModule, RouterLink],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text }}</p>
    }

    @if (!enabled()) {
      <p class="panel notice">Le module <strong>Bienvenue</strong> est désactivé : active-le dans
        <a routerLink="../general">Général</a> et choisis son salon.</p>
    }

    @if (options(); as opts) {
      <div class="columns">
        <section class="panel">
          <h2>Messages</h2>
          <label class="field">
            <span>Arrivée</span>
            <textarea [(ngModel)]="opts.joinMessage"></textarea>
          </label>
          <label class="check"><input type="checkbox" [(ngModel)]="opts.leaveEnabled" /> Annoncer les départs</label>
          <label class="field">
            <span>Départ</span>
            <textarea [(ngModel)]="opts.leaveMessage" [disabled]="!opts.leaveEnabled"></textarea>
          </label>
          <label class="check"><input type="checkbox" [(ngModel)]="opts.sendImage" /> Joindre une carte image (avatar + pseudo)</label>
          <small class="muted">Variables : {{ placeholders() }}</small>
          <div style="margin-top: 14px"><button class="btn" (click)="save()">Enregistrer</button></div>
        </section>

        <section class="panel">
          <h2>Aperçu</h2>
          <p class="preview">{{ preview(opts.joinMessage) }}</p>
          @if (opts.leaveEnabled) {
            <p class="preview">{{ preview(opts.leaveMessage) }}</p>
          }
          <small class="muted">Sans salon choisi, le bot utilise le salon système du serveur.</small>
        </section>
      </div>
    }
  `,
  styles: `.preview { background: var(--panel-2); border-left: 3px solid var(--accent); padding: 10px 14px; border-radius: 6px; }
           .notice { border-color: var(--warn); }`,
})
export class WelcomeTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly options = signal<WelcomeOptions | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);

  protected readonly enabled = computed(() => {
    const settings = this.store.details()?.settings;
    return !settings || settings.modules.includes('welcome');
  });

  protected readonly placeholders = computed(() =>
    Object.keys(this.store.catalog()?.placeholders ?? {}).filter((p) => p !== '{level}').join(' '),
  );

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (id) void this.api.options<WelcomeOptions>(id, 'welcome').then((o) => this.options.set(o));
    });
  }

  protected preview(text: string): string {
    const guild = this.store.details()?.guild;
    return text
      .replaceAll('{user}', '@Alice')
      .replaceAll('{name}', 'Alice')
      .replaceAll('{server}', guild?.name ?? 'le serveur')
      .replaceAll('{count}', String(guild?.memberCount ?? 42));
  }

  async save() {
    try {
      this.options.set(await this.api.saveOptions(this.store.id(), 'welcome', this.options()!));
      this.message.set({ ok: true, text: 'Enregistré : le bot l’applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
