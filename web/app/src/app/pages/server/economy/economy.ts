import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { EconomyOptions, EconomyOverview, ShopItem, roleColor } from '../../../core/models';

type NumberKey = Exclude<keyof EconomyOptions, 'currencyName' | 'currencyEmoji'>;
interface NumberField { key: NumberKey; label: string; hint: string; min: number }

const GAINS: NumberField[] = [
  { key: 'dailyAmount', label: 'Pièces du /daily', hint: 'Une fois par jour (toutes les 20 h).', min: 0 },
  { key: 'streakBonus', label: 'Bonus par jour de série', hint: 'En plus du /daily, pour chaque jour consécutif.', min: 0 },
  { key: 'streakMax', label: 'Série maximale (jours)', hint: 'Au-delà, le bonus ne monte plus.', min: 1 },
  { key: 'gameWin', label: 'Victoire à un jeu', hint: 'Pendu, pierre-feuille-ciseaux (sans mise).', min: 0 },
  { key: 'quizWin', label: 'Bonne réponse au quiz perso', hint: '/quiz-perso', min: 0 },
  { key: 'blindtestPoint', label: 'Point au blind test', hint: 'Versé à la fin de la partie.', min: 0 },
  { key: 'gameDailyCap', label: 'Plafond par jour des jeux', hint: 'Jeux, quiz et blind test ensemble. 0 = sans plafond.', min: 0 },
  { key: 'levelUpCoins', label: 'Passage de niveau', hint: 'À chaque niveau XP gagné.', min: 0 },
];

const SPENDING: NumberField[] = [
  { key: 'maxBet', label: 'Mise maximale', hint: '/coinflip, /dice, /rps avec l’option mise.', min: 1 },
  { key: 'gachaSkipPrice', label: 'Tirer sans attendre (gacha)', hint: 'Bouton sous « prochain tirage dans… ». 0 = désactivé.', min: 0 },
  { key: 'gachaPremiumPrice', label: 'Tirage premium (gacha)', hint: '/gacha-premium : Rare ou mieux garanti. 0 = désactivé.', min: 0 },
];

const EMPTY_ITEM: Omit<ShopItem, 'id'> = {
  name: '', description: '', price: 100, roleId: null, durationHours: null, stock: null, enabled: true,
};

/** Onglet Économie : monnaie, gains, prix, boutique (articles achetés avec /shop), plus riches. */
@Component({
  selector: 'app-server-economy',
  imports: [DatePipe, FormsModule, TranslatePipe],
  templateUrl: './economy.html',
  styleUrl: './economy.scss',
})
export class EconomyTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly i18n = inject(I18n);
  protected readonly roleColor = roleColor;
  protected readonly gains = GAINS;
  protected readonly spending = SPENDING;

  protected readonly options = signal<EconomyOptions | null>(null);
  protected readonly overview = signal<EconomyOverview | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  /** Article en cours d'écriture : nouveau (id null) ou modifié */
  protected readonly editing = signal<{ id: number | null; item: Omit<ShopItem, 'id'> } | null>(null);

  protected readonly assignable = computed(() => this.store.details()?.roles.filter((r) => r.assignable) ?? []);
  protected readonly disabled = computed(() => {
    const settings = this.store.details()?.settings;
    return !!settings && !settings.modules.includes('economy');
  });

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (!id) return;
      this.api.options<EconomyOptions>(id, 'economy').then((o) => this.options.set(o), (e) => this.fail(e));
      void this.refresh();
    });
  }

  protected amount(value: number): string {
    const o = this.options();
    return `${value.toLocaleString(this.i18n.locale())} ${o?.currencyEmoji ?? '🪙'}`;
  }

  protected roleName(id: string | null): string {
    return this.store.details()?.roles.find((r) => r.id === id)?.name ?? '?';
  }

  protected edit(item?: ShopItem): void {
    this.editing.set(item ? { id: item.id, item: { ...item } } : { id: null, item: { ...EMPTY_ITEM } });
  }

  async saveOptions() {
    const o = this.options();
    if (!o) return;
    try {
      const values = { ...o } as Record<string, unknown>;
      for (const field of [...GAINS, ...SPENDING]) values[field.key] = Number(values[field.key]);
      this.options.set(await this.api.saveOptions<EconomyOptions>(this.store.id(), 'economy', values));
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.fail(error);
    }
  }

  async saveItem() {
    const current = this.editing();
    if (!current) return;
    const { item } = current;
    const blank = (value: unknown) => value === null || value === undefined || value === '';
    const body = {
      ...item,
      price: Number(item.price),
      roleId: item.roleId || null,
      durationHours: item.roleId && !blank(item.durationHours) ? Number(item.durationHours) : null,
      stock: blank(item.stock) ? null : Number(item.stock),
    };
    try {
      if (current.id === null) await this.api.createShopItem(this.store.id(), body);
      else await this.api.updateShopItem(this.store.id(), current.id, body);
      this.editing.set(null);
      this.message.set({ ok: true, text: 'Boutique mise à jour.' });
      await this.refresh();
    } catch (error) {
      this.fail(error);
    }
  }

  async remove(item: ShopItem) {
    if (!confirm(this.i18n.t('Retirer « {name} » de la boutique ?', { name: item.name }))) return;
    try {
      await this.api.deleteShopItem(this.store.id(), item.id);
      await this.refresh();
    } catch (error) {
      this.fail(error);
    }
  }

  private async refresh() {
    try {
      this.overview.set(await this.api.economy(this.store.id()));
    } catch (error) {
      this.fail(error);
    }
  }

  private fail(error: unknown) {
    this.message.set({ ok: false, text: errorMessage(error) });
  }
}
