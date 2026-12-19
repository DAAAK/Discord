import { Component, computed, effect, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { KINDS, KindDef } from './kinds';

type Row = Record<string, string | number>;

/** Onglet Contenu : GIFs, webtoons et streamers. */
@Component({
  selector: 'app-server-content',
  imports: [FormsModule, NgTemplateOutlet, TranslatePipe],
  templateUrl: './content.html',
  styles: `.sub { display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap; }
           td input, td select, td textarea { width: 100%; }
           .actions { white-space: nowrap; text-align: right; }`,
})
export class ContentTab {
  private readonly api = inject(ApiService);
  private readonly i18n = inject(I18n);
  protected readonly store = inject(GuildStore);
  protected readonly kinds = KINDS;

  protected readonly current = signal<KindDef>(KINDS[0]);
  protected readonly rows = signal<Row[] | null>(null);
  protected readonly editing = signal<string | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected draft: Row = {};
  protected edit: Row = {};

  protected readonly moduleOff = computed(() => {
    const settings = this.store.details()?.settings;
    return !!settings && !settings.modules.includes(this.current().module);
  });

  constructor() {
    effect(() => {
      const id = this.store.id();
      const kind = this.current();
      if (id) void this.load(id, kind);
    });
  }

  private async load(id: string, def: KindDef) {
    this.rows.set(null);
    this.editing.set(null);
    this.draft = this.empty(def);
    try {
      this.rows.set(await this.api.content<Row>(id, def.kind));
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  private empty(def: KindDef): Row {
    const row: Row = { [def.key.name]: '' };
    for (const f of def.fields) row[f.name] = f.type === 'number' ? 0 : (f.options?.[0] ?? '');
    return row;
  }

  protected select(def: KindDef) {
    this.message.set(null);
    this.current.set(def);
  }

  protected startEdit(row: Row) {
    this.edit = { ...row };
    this.editing.set(String(row[this.current().key.name]));
  }

  private async run(action: () => Promise<unknown>, success: string) {
    try {
      await action();
      this.message.set({ ok: true, text: success });
      await this.load(this.store.id(), this.current());
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  add() {
    const def = this.current();
    return this.run(() => this.api.createContent(this.store.id(), def.kind, this.draft), 'Ajouté.');
  }

  save(key: string) {
    const def = this.current();
    return this.run(() => this.api.updateContent(this.store.id(), def.kind, key, this.edit), 'Modifié.');
  }

  remove(key: string) {
    if (!confirm(this.i18n.t('Supprimer « {name} » ?', { name: key }))) return;
    const def = this.current();
    return this.run(() => this.api.deleteContent(this.store.id(), def.kind, key), 'Supprimé.');
  }

  protected keyOf(row: Row): string {
    return String(row[this.current().key.name]);
  }
}
