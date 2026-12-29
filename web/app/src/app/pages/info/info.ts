import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { I18n, TranslatePipe } from '../../core/i18n';
import { GachaRarity, GachaTier, ServerInfo, ServerQuests } from '../../core/models';
import { BestPage } from '../best/best';
import { KINDS } from '../server/economy/economy';
import { TIER_BONUSES } from '../server/gacha/gacha';
import { GODS } from '../server/krosmoz/krosmoz';

type Tab = 'cards' | 'gacha' | 'animes' | 'shop' | 'levels' | 'gods' | 'quests';

/**
 * « Infos du serveur » pour tous ses membres, en lecture seule : cartes du gacha, raretés et classements,
 * boutique et plus riches, récompenses de niveau, bonus des dieux et quêtes (avec l'avancée du membre). Les admins règlent tout ça dans la gestion du serveur ;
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
    if (info.gacha) tabs.push({ key: 'cards', label: '🏆 Cartes' }, { key: 'gacha', label: '🎴 Gacha' }, { key: 'animes', label: '🏅 Animes' });
    if (info.shop) tabs.push({ key: 'shop', label: '💰 Économie' });
    if (info.levelRoles) tabs.push({ key: 'levels', label: '🎖️ Niveaux' });
    if (info.gods) tabs.push({ key: 'gods', label: '🙏 Dieux' });
    if (info.quests) tabs.push({ key: 'quests', label: '🎯 Quêtes' });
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

  /** Bonus des paliers de collection, dans l'ordre du tableau (clé de réglage → texte) */
  protected readonly tierBonuses = TIER_BONUSES;

  protected tierLabel(tier: GachaTier | undefined): string {
    if (!tier) return '';
    return `${tier.emoji} ${this.i18n.language() === 'en' ? tier.labelEn : tier.label}`;
  }

  protected tierByKey(key: string | null): GachaTier | undefined {
    return this.info()?.gacha?.tiers.find((tier) => tier.key === key);
  }

  protected rarityEmoji(key: string): string {
    return this.info()?.gacha?.rarities.find((r) => r.key === key)?.emoji ?? '';
  }

  /** « ⚪ 1 · 🔵 3 · … » : points de chaque rareté */
  protected pointsText(): string {
    return (this.info()?.gacha?.rarities ?? []).map((r) => `${r.emoji} ${r.points ?? 1}`).join(' · ');
  }

  /** Les quêtes, ou null si le bot ne répond pas */
  protected quests(info: ServerInfo): ServerQuests | null {
    return info.quests && 'periods' in info.quests ? info.quests : null;
  }

  protected percent(progress: number, target: number): number {
    return target ? Math.min(100, Math.round((progress * 100) / target)) : 100;
  }

  protected questLabel(label: { fr: string; en: string }): string {
    return this.i18n.language() === 'en' ? label.en : label.fr;
  }

  protected when(iso: string): string {
    return new Date(iso).toLocaleString(this.i18n.locale(), { weekday: 'long', hour: '2-digit', minute: '2-digit' });
  }

  protected kind(kind: string): string {
    return KINDS.find((k) => k.kind === kind)?.label ?? '';
  }

  protected amount(value: number): string {
    return value.toLocaleString(this.i18n.locale());
  }
}
