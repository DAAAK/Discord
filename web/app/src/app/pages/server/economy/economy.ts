import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { EconomyOptions, EconomyOverview, GachaRarity, ItemKind, MemberRow, ShopItem } from '../../../core/models';

type NumberKey = Exclude<keyof EconomyOptions, 'currencyName' | 'currencyEmoji' | 'chestChannels'>;
interface NumberField { key: NumberKey; label: string; hint: string; min: number; max?: number }

const GAINS: NumberField[] = [
  { key: 'dailyAmount', label: 'Pièces du /daily', hint: 'Une fois par jour (toutes les 20 h).', min: 0 },
  { key: 'streakBonus', label: 'Bonus par jour de série', hint: 'En plus du /daily, pour chaque jour consécutif.', min: 0 },
  { key: 'streakMax', label: 'Série maximale (jours)', hint: 'Au-delà, le bonus ne monte plus.', min: 1 },
  { key: 'levelUpCoins', label: 'Passage de niveau', hint: 'À chaque niveau XP gagné.', min: 0 },
  { key: 'gameDailyCap', label: 'Plafond par jour des jeux', hint: 'Tous les jeux ci-dessous ensemble. 0 = sans plafond.', min: 0 },
];

/** Pièces gagnées à chaque jeu (sans mise), comptées dans le plafond du jour */
const GAMES: NumberField[] = [
  { key: 'hangmanWin', label: 'Pendu gagné', hint: '/pendu : pour celui qui trouve le mot.', min: 0 },
  { key: 'rpsWin', label: 'Pierre-feuille-ciseaux gagné', hint: '/chifoumi sans mise, contre le bot ou en duel.', min: 0 },
  { key: 'quizWin', label: 'Quiz perso trouvé', hint: '/perso, multiplié par le bonus de rapidité.', min: 0 },
  { key: 'quizSpeedBonus', label: 'Bonus de rapidité du quiz perso', hint: 'Multiplicateur si trouvé à la 1re image, un de moins à chaque image (XP aussi). 1 = pas de bonus.', min: 1, max: 5 },
  { key: 'emojiWin', label: 'Quiz emoji trouvé', hint: '/emoji', min: 0 },
  { key: 'anagramWin', label: 'Anagramme trouvée', hint: '/anagramme', min: 0 },
  { key: 'spellWin', label: 'Sort deviné', hint: '/sort (Dofus ou Wakfu)', min: 0 },
  { key: 'draftWin', label: 'Draft gagné', hint: '/draft sans mise (contre le bot ou un membre)', min: 0 },
  { key: 'blindtestPoint', label: 'Point au blind test', hint: 'Par point, versé à la fin de la partie.', min: 0 },
];

/** Gains des jeux de casino (avec mise) */
const CASINO: NumberField[] = [
  { key: 'blackjackBonus', label: "Blackjack d'entrée (%)", hint: '/blackjack : 250 = la mise ×2,5 rendue. Victoire normale : ×2.', min: 200, max: 500 },
  { key: 'slotsJackpot', label: 'Jackpot 💎 de la machine à sous (×)', hint: '/machine : trois 💎. Les autres symboles : ×2 à ×10.', min: 2, max: 1000 },
  { key: 'slotsPair', label: 'Paire à la machine à sous (%)', hint: '150 = la mise ×1,5 rendue. Au-delà d’environ 170, les joueurs gagnent plus qu’ils ne misent sur la durée.', min: 100, max: 1000 },
  { key: 'higherLowerEdge', label: 'Avantage du bot au plus ou moins (%)', hint: '/plusoumoins : retenu à chaque bonne réponse. 0 = jeu équitable.', min: 0, max: 50 },
];

/** /roue (un tour gratuit par jour) et coffres sauvages */
const BONUS: NumberField[] = [
  { key: 'wheelCoins', label: 'Pièces de la roue', hint: '/roue : cases 🪙 (la moitié), 💰 (ce montant) et 💵 (le double). Les autres cases donnent un objet.', min: 0 },
  { key: 'wheelJackpot', label: 'Jackpot 💎 de la roue', hint: '2 % de chance à chaque tour.', min: 0 },
  { key: 'chestEveryMinutes', label: 'Un coffre sauvage toutes les… (minutes)', hint: 'En moyenne, par serveur, seulement dans un salon où on a parlé depuis moins de 30 min. 0 = jamais (5 min au moins).', min: 0, max: 1440 },
  { key: 'chestCoins', label: 'Pièces d’un coffre sauvage', hint: 'De la moitié au double de ce montant, au hasard.', min: 0 },
  { key: 'chestItemChance', label: 'Chance d’un objet en plus (%)', hint: 'Bouclier de série, tour de roue, Double ou rien ou boost de pièces ×2 pendant 1 h.', min: 0, max: 100 },
];

const SPENDING: NumberField[] = [
  { key: 'maxBet', label: 'Mise maximale', hint: '/blackjack, /machine, /plusoumoins ; /pileface, /de, /chifoumi avec l’option mise.', min: 1 },
  { key: 'gachaSkipPrice', label: 'Tirer sans attendre (gacha)', hint: 'Un tirage en plus quand un membre n’en a plus. 0 = désactivé.', min: 0 },
  { key: 'gachaPremiumPrice', label: 'Tirage premium (gacha)', hint: '/premium : Rare ou mieux garanti. 0 = désactivé.', min: 0 },
];

/** Types d'articles : ce que le bot donne tout seul à l'achat */
export const KINDS: { kind: ItemKind; label: string; hint: string }[] = [
  { kind: 'xp_boost', label: "⚡ Boost d'XP", hint: "L'XP des messages est multipliée pendant la durée choisie. Un 2e achat prolonge le boost." },
  { kind: 'xp_pack', label: "⭐ Pack d'XP", hint: "De l'XP tout de suite (passage de niveau et rôles de niveau compris)." },
  { kind: 'gacha', label: '🎴 Tirage gacha garanti', hint: 'Un perso tiré tout de suite, de la rareté choisie ou mieux.' },
  { kind: 'streak_shield', label: '🛡️ Bouclier de série', hint: 'Sauve la série du /daily si le membre oublie un jour.' },
  { kind: 'color', label: '🎨 Couleur de pseudo', hint: 'Le membre choisit sa couleur : le bot crée son rôle de couleur personnel.' },
  { kind: 'crime', label: '🤠 Crime sur l’affiche WANTED', hint: 'Le membre écrit son crime, affiché sur sa carte /profil. /crime pour l’effacer.' },
  { kind: 'mystery_box', label: '🎁 Coffre mystère', hint: 'Au hasard : pièces (30 à 200 % du prix), XP, perso, bouclier… ou le jackpot (5 fois le prix, 5 % de chance).' },
  { kind: 'gacha_pack', label: '🎴 Pack de tirages', hint: 'Plusieurs persos tirés d’un coup (chances normales), résumés dans une seule carte.' },
  { kind: 'coin_boost', label: '💰 Boost de pièces', hint: 'Gains des jeux, du quiz et du blind test multipliés (plafond du jour aussi) pendant la durée choisie.' },
  { kind: 'daily_double', label: '📅 /daily doublé', hint: 'Les prochains /daily rapportent le double.' },
  { kind: 'badge', label: '🏅 Badge de profil', hint: 'Affiché sur /profil, /solde et la page du membre. Une seule fois par membre.' },
  { kind: 'golden_poster', label: '✨ Affiche WANTED dorée', hint: 'La carte /profil en or, pour toujours.' },
  { kind: 'wheel_spin', label: '🎡 Tours de roue', hint: 'Des tours de /roue en plus du tour gratuit du jour, gardés en réserve.' },
  { kind: 'double_win', label: '🎲 Double ou rien', hint: 'Les prochains gains dans un jeu sont doublés (jeux sans mise, ou bénéfice d’une mise gagnée).' },
];

const EMPTY_ITEM: Omit<ShopItem, 'id'> = {
  kind: 'mystery_box', name: '', description: '', price: 100, roleId: null, durationHours: null, amount: null, rarity: null,
  emoji: null, stock: null, enabled: true,
};

/** Onglet Économie : monnaie, gains, prix, boutique (articles achetés avec /boutique), plus riches. */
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
  protected readonly gains = GAINS;
  protected readonly spending = SPENDING;
  protected readonly games = GAMES;
  protected readonly casino = CASINO;
  protected readonly bonus = BONUS;
  protected readonly kinds = KINDS;
  protected readonly boosts = [150, 200, 300];
  protected readonly rarities = signal<GachaRarity[]>([]);

  protected readonly options = signal<EconomyOptions | null>(null);
  protected readonly overview = signal<EconomyOverview | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  /** Solde d'un membre : recherche, membre choisi et nouveau solde */
  protected readonly memberSearch = signal('');
  protected readonly found = signal<MemberRow[]>([]);
  protected readonly target = signal<MemberRow | null>(null);
  protected readonly newBalance = signal<number | null>(null);
  /** Article en cours d'écriture : nouveau (id null) ou modifié */
  protected readonly editing = signal<{ id: number | null; item: Omit<ShopItem, 'id'> } | null>(null);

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
      this.api.gacha(id).then((g) => this.rarities.set(g.rarities), () => undefined);
    });
  }

  protected amount(value: number): string {
    const o = this.options();
    return `${value.toLocaleString(this.i18n.locale())} ${o?.currencyEmoji ?? '🪙'}`;
  }

  protected kindOf(kind: ItemKind) {
    return KINDS.find((k) => k.kind === kind)!;
  }

  protected rarityLabel(key: string | null): string {
    const rarity = this.rarities().find((r) => r.key === key);
    if (!rarity) return key ?? '?';
    return `${rarity.emoji} ${this.i18n.language() === 'en' ? rarity.labelEn : rarity.label}`;
  }

  /** Ce que donne l'article, pour le tableau */
  protected effect(item: ShopItem): string {
    const t = (text: string, values: Record<string, string | number> = {}) => this.i18n.t(text, values);
    switch (item.kind) {
      case 'xp_boost':
        return t('XP ×{x} pendant {hours} h', { x: (item.amount ?? 100) / 100, hours: item.durationHours ?? 0 });
      case 'coin_boost':
        return t('Pièces ×{x} pendant {hours} h', { x: (item.amount ?? 100) / 100, hours: item.durationHours ?? 0 });
      case 'xp_pack':
        return `+${item.amount} XP`;
      case 'gacha_pack':
        return t('{count} tirages', { count: item.amount ?? 0 });
      case 'daily_double':
        return t('{count} /daily doublés', { count: item.amount ?? 0 });
      case 'wheel_spin':
        return t('{count} tours de roue', { count: item.amount ?? 0 });
      case 'double_win':
        return t('{count} gains doublés', { count: item.amount ?? 0 });
      case 'badge':
        return `${item.emoji} ${t('Badge')}`;
      case 'gacha':
        return t('{rarity} ou mieux', { rarity: this.rarityLabel(item.rarity) });
      default:
        return t(this.kindOf(item.kind).label);
    }
  }

  /** Nouveau type choisi : valeurs par défaut utiles */
  protected setKind(item: Omit<ShopItem, 'id'>, kind: ItemKind): void {
    item.kind = kind;
    if (kind === 'xp_boost' || kind === 'coin_boost') Object.assign(item, { amount: 200, durationHours: item.durationHours ?? 24 });
    if (kind === 'gacha_pack') item.amount = 5;
    if (kind === 'daily_double') item.amount = 3;
    if (kind === 'wheel_spin') item.amount = 3;
    if (kind === 'double_win') item.amount = 1;
    if (kind === 'xp_pack') item.amount = 500;
    if (kind === 'gacha') item.rarity = item.rarity ?? 'epic';
  }

  /** Ajoute ou retire un salon des coffres sauvages */
  protected toggleChestChannel(id: string): void {
    const o = this.options();
    if (!o) return;
    const list = o.chestChannels;
    this.options.set({ ...o, chestChannels: list.includes(id) ? list.filter((c) => c !== id) : [...list, id] });
  }

  protected edit(item?: ShopItem): void {
    this.editing.set(item ? { id: item.id, item: { ...item } } : { id: null, item: { ...EMPTY_ITEM } });
  }

  async findMember() {
    const text = this.memberSearch().trim();
    if (!text) return this.found.set([]);
    try {
      this.found.set((await this.api.members(this.store.id(), text, 0, 'coins')).members.slice(0, 10));
    } catch (error) {
      this.fail(error);
    }
  }

  protected pickMember(member: MemberRow): void {
    this.target.set(member);
    this.newBalance.set(member.coins ?? 0);
    this.found.set([]);
    this.memberSearch.set('');
  }

  /** Ajoute (ou retire, si négatif) au nouveau solde en cours de saisie */
  protected nudge(amount: number): void {
    this.newBalance.set(Math.max(0, Number(this.newBalance() ?? 0) + amount));
  }

  async saveBalance() {
    const member = this.target();
    const balance = Number(this.newBalance());
    if (!member || !Number.isInteger(balance) || balance < 0) return;
    try {
      const result = await this.api.setBalance(this.store.id(), member.id, balance);
      this.target.set({ ...member, coins: result.balance });
      this.message.set({
        ok: true,
        text: this.i18n.t('Solde de {name} : {before} → {after}.', {
          name: member.name, before: this.amount(result.before), after: this.amount(result.balance),
        }),
      });
      await this.refresh();
    } catch (error) {
      this.fail(error);
    }
  }

  async saveOptions() {
    const o = this.options();
    if (!o) return;
    try {
      const values = { ...o } as Record<string, unknown>;
      for (const field of [...GAINS, ...GAMES, ...SPENDING, ...CASINO, ...BONUS]) values[field.key] = Number(values[field.key]);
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
      roleId: null,
      durationHours: blank(item.durationHours) ? null : Number(item.durationHours),
      amount: blank(item.amount) ? null : Number(item.amount),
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
