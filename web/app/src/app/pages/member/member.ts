import { Component, computed, effect, inject, input, signal } from '@angular/core';

import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { GachaRarity, GachaTier, PublicAnime, PublicMember, customEmojiUrl } from '../../core/models';

/** Page publique d'un membre : sa carte /profil, ses stats et sa collection gacha (sans connexion). */
@Component({
  selector: 'app-member-page',
  imports: [RouterLink, TranslatePipe],
  templateUrl: './member.html',
  styleUrl: './member.scss',
})
export class MemberPage {
  protected readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  protected readonly emojiUrl = customEmojiUrl;
  readonly guildId = input.required<string>();
  readonly userId = input.required<string>();

  protected readonly page = signal<PublicMember | null>(null);
  protected readonly missing = signal(false);
  protected readonly cardFailed = signal(false);
  protected readonly copied = signal(false);
  protected readonly filter = signal<string | null>(null);
  /** Tous les persos, ou rangés par anime (affiche, trio légendaire) */
  protected readonly view = signal<'all' | 'anime'>('all');

  protected readonly cardUrl = computed(() => `/api/public/members/${this.guildId()}/${this.userId()}/card.png`);
  protected readonly rarities = computed(() => new Map((this.page()?.rarities ?? []).map((r) => [r.key, r])));

  /** Ses titres de collection (« 🥇 Expert de One Piece »), du plus haut palier au plus bas */
  protected readonly titles = computed(() => {
    const page = this.page();
    if (!page) return [];
    return page.animes
      .filter((a) => a.tier)
      .map((a) => ({ anime: a.anime, crown: a.crown, tier: this.tierOf(a.tier)!, text: this.titleOf(a) }))
      .sort((a, b) => page.tiers.indexOf(b.tier) - page.tiers.indexOf(a.tier));
  });

  protected tierOf(key: string | null): GachaTier | undefined {
    return this.page()?.tiers?.find((tier) => tier.key === key);
  }

  /** « 🥇 Expert de One Piece » */
  protected titleOf(anime: PublicAnime): string {
    const tier = this.tierOf(anime.tier);
    if (!tier) return '';
    return `${tier.emoji} ${(this.i18n.language() === 'en' ? tier.titleEn : tier.title).replace('{anime}', anime.anime)}`;
  }

  protected readonly counts = computed(() => {
    const cards = this.page()?.cards ?? [];
    return (this.page()?.rarities ?? []).map((rarity) => ({
      rarity,
      count: cards.filter((card) => card.rarity === rarity.key).length,
    }));
  });

  protected readonly shown = computed(() => {
    const cards = this.page()?.cards ?? [];
    const filter = this.filter();
    return filter ? cards.filter((card) => card.rarity === filter) : cards;
  });

  constructor() {
    effect(() => {
      this.missing.set(false);
      this.api.publicMember(this.guildId(), this.userId()).then(
        (page) => {
          this.page.set(page);
          document.title = `${page.member.name} • ${page.guild.name}`;
        },
        () => this.missing.set(true),
      );
    });
  }

  protected label(rarity: GachaRarity | undefined): string {
    if (!rarity) return '';
    return this.i18n.language() === 'en' ? rarity.labelEn : rarity.label;
  }

  /** Persos du trio légendaire que ce membre possède (0 à 3) */
  protected trioOwned(anime: PublicAnime): number {
    return anime.trio.filter((character) => character.mine).length;
  }

  /** « Luffy, Zoro, Robin » : ses persos de cet anime */
  protected namesOf(anime: string): string {
    return (this.page()?.cards ?? []).filter((card) => card.anime === anime).map((card) => card.name).join(', ');
  }

  protected toggleFilter(key: string): void {
    this.filter.set(this.filter() === key ? null : key);
  }

  async share(): Promise<void> {
    await navigator.clipboard.writeText(location.href);
    this.copied.set(true);
    setTimeout(() => this.copied.set(false), 2000);
  }
}
