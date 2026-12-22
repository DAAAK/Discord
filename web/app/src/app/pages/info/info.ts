import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { GachaRarity, ServerInfo } from '../../core/models';
import { BestPage } from '../best/best';
import { KINDS } from '../server/economy/economy';
import { GODS } from '../server/krosmoz/krosmoz';

type Tab = 'cards' | 'gacha' | 'shop' | 'levels' | 'gods';

/**
 * « Infos du serveur » pour tous ses membres, en lecture seule : cartes du gacha, raretés et classements,
 * boutique et plus riches, récompenses de niveau et bonus des dieux. Les admins règlent tout ça dans la gestion du serveur ;
 * un onglet n'apparaît que si son module est actif. L'onglet ouvert est dans l'adresse (?tab=…) pour le partager.
 */
@Component({
  selector: 'app-info-page',
  imports: [BestPage, RouterLink, TranslatePipe],
  templateUrl: './info.html',
  styleUrl: './info.scss',
})
export class InfoPage {
  private readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  readonly guildId = input.required<string>();
  readonly tab = input<string>();

  protected readonly info = signal<ServerInfo | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly gods = GODS;

  /** Onglets des modules actifs (les cartes : module gacha) */
  protected readonly tabs = computed(() => {
    const info = this.info();
    if (!info) return [];
    const tabs: { key: Tab; label: string }[] = [];
    if (info.gacha) tabs.push({ key: 'cards', label: '🏆 Cartes' }, { key: 'gacha', label: '🎴 Gacha' });
    if (info.shop) tabs.push({ key: 'shop', label: '💰 Économie' });
    if (info.levelRoles) tabs.push({ key: 'levels', label: '🎖️ Niveaux' });
    if (info.gods) tabs.push({ key: 'gods', label: '🙏 Dieux' });
    return tabs;
  });
  protected readonly current = computed(() => {
    const tabs = this.tabs();
    return tabs.find((t) => t.key === this.tab())?.key ?? tabs[0]?.key ?? null;
  });

  constructor() {
    effect(() => {
      const id = this.guildId();
      this.info.set(null);
      this.error.set(null);
      this.api.serverInfo(id).then(
        (info) => this.info.set(info),
        (error) => this.error.set(errorMessage(error)),
      );
    });
  }

  protected label(rarity: GachaRarity): string {
    return this.i18n.language() === 'en' ? rarity.labelEn : rarity.label;
  }

  protected rarityEmoji(key: string): string {
    return this.info()?.gacha?.rarities.find((r) => r.key === key)?.emoji ?? '';
  }

  /** « ⚪ 1 · 🔵 3 · … » : points de chaque rareté */
  protected pointsText(): string {
    return (this.info()?.gacha?.rarities ?? []).map((r) => `${r.emoji} ${r.points ?? 1}`).join(' · ');
  }

  protected kind(kind: string): string {
    return KINDS.find((k) => k.kind === kind)?.label ?? '';
  }

  protected amount(value: number): string {
    return value.toLocaleString(this.i18n.locale());
  }
}
