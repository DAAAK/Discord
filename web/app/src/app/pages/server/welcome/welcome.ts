import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { CardPreview } from '../../../shared/card-preview';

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
  imports: [FormsModule, RouterLink, CardPreview, TranslatePipe],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text | t }}</p>
    }

    @if (!enabled()) {
      <p class="panel notice">{{ 'Le module' | t }} <strong>{{ 'Bienvenue' | t }}</strong> {{ 'est désactivé : active-le dans' | t }}
        <a routerLink="../general">{{ 'Général' | t }}</a> {{ 'et choisis son salon.' | t }}</p>
    }

    @if (options(); as opts) {
      <div class="columns">
        <section class="panel">
          <h2>{{ 'Messages' | t }}</h2>
          <label class="field">
            <span>{{ 'Arrivée' | t }}</span>
            <textarea [(ngModel)]="opts.joinMessage"></textarea>
          </label>
          <label class="check"><input type="checkbox" [(ngModel)]="opts.leaveEnabled" /> {{ 'Annoncer les départs' | t }}</label>
          <label class="field">
            <span>{{ 'Départ' | t }}</span>
            <textarea [(ngModel)]="opts.leaveMessage" [disabled]="!opts.leaveEnabled"></textarea>
          </label>
          <label class="check"><input type="checkbox" [(ngModel)]="opts.sendImage" /> {{ 'Joindre une carte image (avatar + pseudo)' | t }}</label>
          @if (opts.sendImage) {
            <label class="field">
              <span>{{ "Phrases de la carte d'arrivée" | t }} <small class="muted">{{ '(une par ligne, tirée au hasard)' | t }}</small></span>
              <textarea rows="6" [(ngModel)]="opts.joinLines"></textarea>
            </label>
            @if (opts.leaveEnabled) {
              <label class="field">
                <span>{{ 'Phrases de la carte de départ' | t }} <small class="muted">{{ '(une par ligne, tirée au hasard)' | t }}</small></span>
                <textarea rows="6" [(ngModel)]="opts.leaveLines"></textarea>
              </label>
            }
          }
          <small class="muted">{{ 'Variables :' | t }} {{ placeholders() }}</small>
          <div style="margin-top: 14px"><button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button></div>
        </section>

        <section class="panel">
          <h2>{{ 'Aperçu' | t }}</h2>
          <p class="preview">{{ preview(opts.joinMessage) }}</p>
          @if (opts.leaveEnabled) {
            <p class="preview">{{ preview(opts.leaveMessage) }}</p>
          }
          @if (opts.sendImage) {
            <h3>{{ 'La carte, avec ta photo de profil' | t }}</h3>
            <app-card-preview card="welcome" [guildId]="store.id()" [joining]="selected().joining"
                              [message]="selectedLine(opts)" />
            <p class="muted">{{ 'Une de ces phrases est tirée au hasard. Clique sur une phrase pour voir sa carte :' | t }}</p>
            <ul class="card-lines">
              @for (line of lines(opts.joinLines); track $index) {
                <li><button type="button" [class.active]="selected().joining && selected().index === $index"
                            (click)="selected.set({ joining: true, index: $index })">👋 {{ preview(line, true) }}</button></li>
              }
              @if (opts.leaveEnabled) {
                @for (line of lines(opts.leaveLines); track $index) {
                  <li><button type="button" [class.active]="!selected().joining && selected().index === $index"
                              (click)="selected.set({ joining: false, index: $index })">💤 {{ preview(line, true) }}</button></li>
                }
              }
            </ul>
          }
          <small class="muted">{{ 'Sans salon choisi, le bot utilise le salon système du serveur.' | t }}</small>
        </section>
      </div>
    }
  `,
  styles: `.preview { background: var(--panel-2); border-left: 3px solid var(--accent); padding: 10px 14px; border-radius: 6px; }
           .notice { border-color: var(--warn); }
           .card-lines { padding-left: 0; list-style: none; margin: 6px 0 12px; } .card-lines li { margin: 2px 0; }
           .card-lines button { all: unset; cursor: pointer; display: block; width: 100%; padding: 4px 8px; border-radius: 6px; }
           .card-lines button:hover { background: var(--panel-2); }
           .card-lines button.active { background: var(--panel-2); outline: 1px solid var(--accent); }`,
})
export class WelcomeTab {
  private readonly api = inject(ApiService);
  private readonly i18n = inject(I18n);
  protected readonly store = inject(GuildStore);
  protected readonly options = signal<WelcomeForm | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  /** Phrase dont on montre la carte */
  protected readonly selected = signal({ joining: true, index: 0 });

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

  /** La phrase choisie (texte brut : le bot remplace lui-même les variables). */
  protected selectedLine(form: WelcomeForm): string {
    const { joining, index } = this.selected();
    const lines = this.lines(joining ? form.joinLines : form.leaveLines);
    return lines[index] ?? lines[0] ?? '';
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
      .replaceAll('{server}', guild?.name ?? this.i18n.t('le serveur'))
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
