import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { BestCards, GachaRarity } from '../../core/models';

const PAGE_SIZE = 10;

/**
 * Meilleures cartes du gacha d'un serveur (réservé à ses membres) : les persos les plus populaires d'AniList,
 * 10 par page, avec leur rareté et qui les possède. Même liste que /meilleures-cartes sur Discord.
 */
@Component({
  selector: 'app-best-page',
  imports: [RouterLink, TranslatePipe],
  templateUrl: './best.html',
  styleUrl: './best.scss',
})
export class BestPage {
  private readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  readonly guildId = input.required<string>();

  protected readonly data = signal<BestCards | null>(null);
  protected readonly page = signal(0);
  protected readonly loading = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly rarities = computed(() => new Map((this.data()?.rarities ?? []).map((r) => [r.key, r])));
  /** La rareté de la page affichée (celle de sa 1re carte) */
  protected readonly current = computed(() => this.rarities().get(this.data()?.cards[0]?.rarity ?? ''));

  constructor() {
    effect(() => {
      void this.load(this.page());
    });
  }

  private async load(page: number): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      this.data.set(await this.api.bestCards(this.guildId(), page));
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.loading.set(false);
    }
  }

  protected go(step: number): void {
    const last = this.data()?.lastPage ?? 0;
    this.page.set(Math.min(last, Math.max(0, this.page() + step)));
  }

  /** Aller au début d'une rareté (Mythique : rang 1, Légendaire : rang 51…) */
  protected jump(rarity: GachaRarity): void {
    this.page.set(Math.floor((rarity.ranks[0] - 1) / PAGE_SIZE));
  }

  protected label(rarity: GachaRarity | undefined): string {
    return rarity ? (this.i18n.language() === 'en' ? rarity.labelEn : rarity.label) : '';
  }

  protected first(): number {
    return this.page() * PAGE_SIZE + 1;
  }
}
