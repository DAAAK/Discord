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
  cardJoinMessages: string[];
  cardLeaveMessages: string[];
}

/** Les listes de phrases s'éditent dans un textarea, une phrase par ligne. */
interface WelcomeForm extends WelcomeOptions {
  joinLines: string;
  leaveLines: string;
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
          @if (opts.sendImage) {
            <label class="field">
              <span>Phrases de la carte d'arrivée <small class="muted">(une par ligne, tirée au hasard)</small></span>
              <textarea rows="6" [(ngModel)]="opts.joinLines"></textarea>
            </label>
            @if (opts.leaveEnabled) {
              <label class="field">
                <span>Phrases de la carte de départ <small class="muted">(une par ligne, tirée au hasard)</small></span>
                <textarea rows="6" [(ngModel)]="opts.leaveLines"></textarea>
              </label>
            }
          }
          <small class="muted">Variables : {{ placeholders() }}</small>
          <div style="margin-top: 14px"><button class="btn" (click)="save()">Enregistrer</button></div>
        </section>

        <section class="panel">
          <h2>Aperçu</h2>
          <p class="preview">{{ preview(opts.joinMessage) }}</p>
          @if (opts.leaveEnabled) {
            <p class="preview">{{ preview(opts.leaveMessage) }}</p>
          }
          @if (opts.sendImage) {
            <h3>Sous l'avatar, sur la carte</h3>
            <p class="muted">Une de ces phrases, au hasard :</p>
            <ul class="card-lines">
              @for (line of lines(opts.joinLines); track $index) {
                <li>👋 {{ preview(line, true) }}</li>
              }
              @if (opts.leaveEnabled) {
                @for (line of lines(opts.leaveLines); track $index) {
                  <li>💤 {{ preview(line, true) }}</li>
                }
              }
            </ul>
          }
          <small class="muted">Sans salon choisi, le bot utilise le salon système du serveur.</small>
        </section>
      </div>
    }
  `,
  styles: `.preview { background: var(--panel-2); border-left: 3px solid var(--accent); padding: 10px 14px; border-radius: 6px; }
           .notice { border-color: var(--warn); }
           .card-lines { padding-left: 4px; list-style: none; margin: 6px 0 12px; } .card-lines li { margin: 3px 0; }`,
})
export class WelcomeTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly options = signal<WelcomeForm | null>(null);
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
      if (id) void this.api.options<WelcomeOptions>(id, 'welcome').then((o) => this.options.set(this.toForm(o)));
    });
  }

  private toForm(options: WelcomeOptions): WelcomeForm {
    return { ...options, joinLines: options.cardJoinMessages.join('\n'), leaveLines: options.cardLeaveMessages.join('\n') };
  }

  protected lines(text: string): string[] {
    return text.split('\n').map((line) => line.trim()).filter(Boolean);
  }

  /** onCard : sur l'image, {user} s'affiche comme le pseudo (pas de mention possible). */
  protected preview(text: string, onCard = false): string {
    const guild = this.store.details()?.guild;
    return text
      .replaceAll('{user}', onCard ? 'Alice' : '@Alice')
      .replaceAll('{name}', 'Alice')
      .replaceAll('{server}', guild?.name ?? 'le serveur')
      .replaceAll('{count}', String(guild?.memberCount ?? 42));
  }

  async save() {
    try {
      const { joinLines, leaveLines, ...form } = this.options()!;
      const saved = await this.api.saveOptions<WelcomeOptions>(this.store.id(), 'welcome', {
        ...form,
        cardJoinMessages: this.lines(joinLines),
        cardLeaveMessages: this.lines(leaveLines),
      });
      this.options.set(this.toForm(saved));
      this.message.set({ ok: true, text: 'Enregistré : le bot l’applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
