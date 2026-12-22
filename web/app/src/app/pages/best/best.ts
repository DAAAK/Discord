import { Component, ElementRef, OnDestroy, computed, effect, inject, input, signal, viewChild } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { BestCard, BestCards, BestSearch, GachaRarity } from '../../core/models';

/** Cartes chargées à la fois (le maximum d'AniList par requête) */
const BLOCK = 50;

/**
 * Meilleures cartes du gacha d'un serveur (réservé à ses membres) : les persos les plus populaires d'AniList,
 * avec leur rareté et qui les possède. Même liste que /meilleures-cartes sur Discord. Une seule liste :
 * les 50 cartes suivantes se chargent toutes seules quand on arrive en bas. Une recherche (nom ou anime) remplace
 * la liste par les cartes trouvées.
 */
@Component({
  selector: 'app-best-page',
  imports: [NgTemplateOutlet, TranslatePipe],
  templateUrl: './best.html',
  styleUrl: './best.scss',
})
export class BestPage implements OnDestroy {
  private readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  readonly guildId = input.required<string>();

  protected readonly info = signal<BestCards | null>(null);
  protected readonly cards = signal<BestCard[]>([]);
  /** Prochain bloc à charger, ou null une fois la fin atteinte */
  private next: number | null = 0;
  /** Change à chaque saut de rareté : les réponses d'avant sont ignorées */
  private run = 0;
  protected readonly loading = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly done = signal(false);

  private readonly sentinel = viewChild<ElementRef<HTMLElement>>('sentinel');
  private observer?: IntersectionObserver;

  /** Texte tapé dans la recherche ; les résultats arrivent 300 ms après la dernière touche */
  protected readonly query = signal('');
  protected readonly found = signal<BestSearch | null>(null);
  protected readonly searching = computed(() => this.query().trim().length >= 2);
  private searchTimer?: ReturnType<typeof setTimeout>;
  private searchRun = 0;

  protected readonly rarities = computed(() => new Map((this.info()?.rarities ?? []).map((r) => [r.key, r])));
  /** La rareté où commence la liste affichée */
  protected readonly current = computed(() => this.rarities().get(this.cards()[0]?.rarity ?? ''));

  constructor() {
    void this.more();
    effect(() => {
      const element = this.sentinel()?.nativeElement;
      this.observer?.disconnect();
      if (!element) return;
      this.observer = new IntersectionObserver((entries) => {
        if (entries.some((entry) => entry.isIntersecting)) void this.more();
      }, { rootMargin: '600px' });
      this.observer.observe(element);
    });
  }

  ngOnDestroy(): void {
    this.observer?.disconnect();
    clearTimeout(this.searchTimer);
  }

  protected type(text: string): void {
    this.query.set(text);
    clearTimeout(this.searchTimer);
    const q = text.trim();
    const run = ++this.searchRun;
    this.error.set(null);
    if (q.length < 2) {
      this.found.set(null);
      return;
    }
    this.searchTimer = setTimeout(async () => {
      try {
        const found = await this.api.bestSearch(this.guildId(), q);
        if (run === this.searchRun) this.found.set(found);
      } catch (error) {
        if (run === this.searchRun) this.error.set(errorMessage(error));
      }
    }, 300);
  }

  /** Charge les 50 cartes suivantes */
  protected async more(): Promise<void> {
    const page = this.next;
    if (page === null || this.loading()) return;
    const run = this.run;
    this.loading.set(true);
    this.error.set(null);
    try {
      const data = await this.api.bestCards(this.guildId(), page);
      if (run !== this.run) return;
      this.info.set(data);
      this.cards.update((cards) => [...cards, ...data.cards]);
      this.next = page < data.lastPage ? page + 1 : null;
      this.done.set(this.next === null);
    } catch (error) {
      if (run === this.run) this.error.set(errorMessage(error));
    } finally {
      if (run === this.run) this.loading.set(false);
    }
  }

  /** Recommencer la liste au début d'une rareté (Mythique : rang 1, Légendaire : rang 51…) */
  protected jump(rarity: GachaRarity): void {
    this.type('');
    this.run++;
    this.next = Math.floor((rarity.ranks[0] - 1) / BLOCK);
    this.cards.set([]);
    this.done.set(false);
    this.loading.set(false);
    void this.more();
  }

  protected label(rarity: GachaRarity | undefined): string {
    return rarity ? (this.i18n.language() === 'en' ? rarity.labelEn : rarity.label) : '';
  }
}
