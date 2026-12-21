import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { GachaRarity, Market, MarketSale } from '../../core/models';

/**
 * Marché gacha d'un serveur (réservé à ses membres) : les persos en vente à prix fixe, achat en un clic.
 * Mêmes ventes que /marche sur Discord ; le bot fait l'échange et l'annonce dans le salon gacha.
 */
@Component({
  selector: 'app-market-page',
  imports: [FormsModule, RouterLink, TranslatePipe],
  templateUrl: './market.html',
  styleUrl: './market.scss',
})
export class MarketPage {
  private readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  readonly guildId = input.required<string>();

  protected readonly market = signal<Market | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly busy = signal(false);
  protected readonly search = signal('');
  protected readonly myId = this.api.me()?.user.id ?? '';
  /** Formulaire « Vendre un perso » */
  protected sellCharacter: number | null = null;
  protected sellPrice: number | null = null;

  protected readonly rarities = computed(() => new Map((this.market()?.rarities ?? []).map((r) => [r.key, r])));
  protected readonly sales = computed(() => {
    const query = this.search().trim().toLowerCase();
    return (this.market()?.sales ?? []).filter(
      (s) => !query || s.name.toLowerCase().includes(query) || (s.anime ?? '').toLowerCase().includes(query),
    );
  });

  constructor() {
    effect(() => void this.load(this.guildId()));
  }

  protected rarity(key: string): GachaRarity | undefined {
    return this.rarities().get(key);
  }

  protected rarityLabel(key: string): string {
    const r = this.rarity(key);
    return r ? (this.i18n.language() === 'en' ? r.labelEn : r.label) : key;
  }

  protected price(amount: number): string {
    return `${amount.toLocaleString(this.i18n.locale())} ${this.market()?.currency?.emoji ?? ''}`;
  }

  private async load(guildId: string) {
    try {
      this.market.set(await this.api.market(guildId));
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }

  protected async buy(sale: MarketSale) {
    const text = this.i18n.t('Acheter {name} pour {price} ?', { name: sale.name, price: this.price(sale.price) });
    if (!confirm(text)) return;
    await this.act('buy', sale.characterId, sale.price, 'Acheté ! Le perso est dans ta collection.');
  }

  protected async cancel(sale: MarketSale) {
    await this.act('cancel', sale.characterId, 0, 'Vente retirée du marché.');
  }

  protected async sell() {
    if (!this.sellCharacter || !this.sellPrice || this.sellPrice < 1) return;
    await this.act('sell', this.sellCharacter, Math.floor(this.sellPrice), 'Mis en vente ! Annoncé dans le salon gacha sur Discord.');
    this.sellCharacter = this.sellPrice = null;
  }

  private async act(action: 'sell' | 'cancel' | 'buy', character: number, price: number, success: string) {
    this.busy.set(true);
    try {
      await this.api.marketAction(this.guildId(), action, character, price);
      this.message.set({ ok: true, text: success });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
    await this.load(this.guildId());
    this.busy.set(false);
  }
}
