import { Component, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { GachaOverview, GachaRarity } from '../../../core/models';

const RARITY_KEYS = ['common', 'rare', 'epic', 'legendary', 'mythic'];
type GachaOptions = { cooldownMinutes: number; rollsPerCooldown: number } & Record<string, number>;

/** Gacha exclusif : claim et persos déjà pris */
const CLAIM_FIELDS = [
  { key: 'claimPrioritySeconds', label: 'Priorité du lanceur (secondes)', hint: 'Pendant ce temps, seul celui qui a lancé /gacha peut claim le perso. 0 = pas de priorité : le premier qui clique le garde.', max: 60 },
  { key: 'claimCooldownMinutes', label: 'Délai entre deux claims (minutes)', hint: 'Après avoir claim un perso, un membre attend ce délai avant d’en claim un autre. 0 = pas de délai.', max: 10080 },
  { key: 'takenOwnerCoins', label: 'Pièces pour le propriétaire', hint: 'Quand /gacha tire un perso déjà pris, son propriétaire gagne ces pièces (économie active).', max: 1000000 },
  { key: 'takenRollerCoins', label: 'Pièces de consolation', hint: 'Pour celui qui a tiré un perso déjà pris (économie active).', max: 1000000 },
  { key: 'trioCoins', label: 'Bonus du trio légendaire', hint: 'Une fois par anime : quand un membre réunit les 3 persos les plus populaires d’un même anime (économie active). 0 = pas de bonus.', max: 1000000 },
];

/** Lignes du tableau des paliers : réglage tier<Palier><Bonus>, texte, signe et unité de la valeur, explication */
export const TIER_BONUSES = [
  { key: 'Count', label: 'Persos de l’anime à avoir', sign: '', unit: 'persos', hint: 'Nombre de persos différents de cet anime qu’un membre doit posséder, toutes raretés confondues. 0 = palier désactivé.' },
  { key: 'Affinity', label: '🎯 Affinité de tirage', sign: '', unit: '%', hint: 'À chaque /gacha, chance que le perso soit un perso encore libre de cet anime. La rareté est tirée normalement avant (elle ne change pas). Chaque anime du membre tente sa chance séparément.' },
  { key: 'Priority', label: '⏱️ Priorité de claim du n°1', sign: '', unit: 's', hint: 'Seulement pour le n°1 de l’anime (celui qui en a le plus de persos) : quand quelqu’un tire un perso libre de cet anime, il peut le claim pendant ces secondes, comme le lanceur. Les autres attendent la fin des deux priorités.' },
  { key: 'Royalty', label: '💰 Royalties', sign: '+', unit: 'pièces', hint: 'Quand un autre membre tire avec /gacha un perso de cet anime qui t’appartient déjà, tu gagnes ces pièces en plus des pièces habituelles du propriétaire (module Économie actif).' },
  { key: 'FusionAnime', label: '🧬 Fusion favorite', sign: '', unit: '%', hint: 'Quand les 5 persos d’une /fusion (même rareté) viennent tous de cet anime : chance que le perso obtenu soit aussi de cet anime, s’il en reste un libre dans la rareté obtenue.' },
  { key: 'FusionJump', label: '⏫ Saut de rareté en fusion', sign: '', unit: '%', hint: 'Même condition : chance que la fusion monte de deux raretés au lieu d’une (Communs → Épique, Rares → Légendaire). Jamais jusqu’à Mythique : 5 Épiques donnent toujours un Légendaire.' },
  { key: 'ClaimCut', label: '⚡ Claim plus rapide', sign: '−', unit: '%', hint: 'Après le claim d’un perso de cet anime, le délai avant le claim suivant est réduit de ce pourcentage (s’ajoute au bonus d’Osamodas).' },
  { key: 'Quiz', label: '🧠 Bonus aux quiz', sign: '+', unit: '%', hint: 'Pièces gagnées en plus à /perso, /anagramme et /emoji quand la réponse vient de cet anime.' },
  { key: 'Coins', label: '🎁 Prime : pièces', sign: '+', unit: 'pièces', hint: 'Donnée une seule fois, en atteignant ce palier sur un anime (module Économie actif).' },
  { key: 'Tickets', label: '🎁 Prime : lancers /gacha', sign: '+', unit: 'lancers', hint: 'Lancers /gacha gratuits, donnés une seule fois en atteignant ce palier sur un anime.' },
  { key: 'Spins', label: '🎁 Prime : tours de roue', sign: '+', unit: 'tours', hint: 'Tours de /roue gratuits, donnés une seule fois en atteignant ce palier sur un anime (module Économie actif).' },
];

const TIER_KEYS = ['bronze', 'silver', 'gold', 'diamond'];

/** tierBronzeCount, tierSilverAffinity… */
export function tierKey(tier: string, bonus: string): string {
  return 'tier' + tier[0].toUpperCase() + tier.slice(1) + bonus;
}

/** xpCommon, xpRare… */
function xpKey(rarity: string): string {
  return 'xp' + rarity[0].toUpperCase() + rarity.slice(1);
}

/** chanceCommon, chanceRare… (%) */
function chanceKey(rarity: string): string {
  return 'chance' + rarity[0].toUpperCase() + rarity.slice(1);
}

/** Onglet Gacha : tirages par période, claim, raretés (chances et XP, modifiables). Les classements sont dans « Infos du serveur ». */
@Component({
  selector: 'app-server-gacha',
  imports: [FormsModule, TranslatePipe],
  styles: ['.spaced { margin-top: 20px; }', '.nowrap { white-space: nowrap; }'],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text | t }}</p>
    }
    <div class="columns">
      <section class="panel">
        <h2>{{ 'Réglages' | t }}</h2>
        <p class="muted">{{ "Avec /gacha, chaque membre tire un perso d'anime au hasard parmi les {count} plus populaires d'AniList." | t: { count: (overview()?.pool ?? 5000).toLocaleString(i18n.locale()) } }}</p>
        <label class="field">
          <span>{{ 'Tirages par période' | t }}</span>
          <input type="number" min="1" max="50" [(ngModel)]="rolls" />
          <small>{{ 'Nombre de /gacha par membre avant de devoir attendre la recharge.' | t }}</small>
        </label>
        <label class="field">
          <span>{{ 'Durée de la période (minutes)' | t }}</span>
          <input type="number" min="5" max="1440" [(ngModel)]="cooldown" />
          <small>{{ 'La période commence au premier tirage ; à la fin, tous les tirages reviennent. 5 tirages et 60 minutes = 5 tirages par heure.' | t }}</small>
        </label>
        <h2 class="spaced">{{ 'Gacha exclusif' | t }}</h2>
        <p class="muted">{{ 'Chaque perso n’existe qu’une fois sur le serveur. Sous /gacha, le premier qui clique sur Claim le garde (le lanceur peut avoir quelques secondes de priorité).' | t }}</p>
        @for (f of claimFields; track f.key) {
          <label class="field">
            <span>{{ f.label | t }}</span>
            <input type="number" min="0" [max]="f.max" [(ngModel)]="claim[f.key]" />
            <small>{{ f.hint | t }}</small>
          </label>
        }
        <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
      </section>

      <section class="panel">
        <h2>{{ 'Raretés' | t }}</h2>
        <p class="muted">{{ "Plus un perso est aimé sur AniList, plus il est rare. L'XP (modifiable) est donnée si le module XP est actif, aussi pour une fusion." | t }}</p>
        <p class="muted">{{ 'Chance : la probabilité de tirer chaque rareté avec /gacha (aussi le tirage premium et les packs). Le total doit faire 100 %.' | t }}</p>
        <table class="list">
          <thead><tr><th>{{ 'Rareté' | t }}</th><th>{{ 'Chance' | t }}</th><th>{{ 'Popularité' | t }}</th><th>XP</th></tr></thead>
          <tbody>
            @for (r of overview()?.rarities; track r.key) {
              <tr>
                <td><span [style.color]="r.color">{{ r.emoji }} {{ '★'.repeat(r.stars) }}</span> {{ label(r) }}</td>
                <td><input type="number" min="0" max="100" step="0.01" style="width: 90px" [(ngModel)]="chance[r.key]" /> %</td>
                <td class="muted">{{ 'n°{from} à {to}' | t: { from: r.ranks[0], to: r.ranks[1] } }}</td>
                <td><input type="number" min="0" style="width: 90px" [(ngModel)]="xp[r.key]" /></td>
              </tr>
            }
          </tbody>
        </table>
        <p class="badge" [class.ok]="chanceTotal() === 100" [class.danger]="chanceTotal() !== 100">
          {{ 'Total des chances : {total} %' | t: { total: chanceTotal() } }}
        </p>
        <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
      </section>
    </div>

    <section class="panel spaced">
      <h2>🏅 {{ 'Paliers de collection par anime' | t }}</h2>
      <p class="muted">{{ 'Le palier d’un membre sur un anime dépend seulement du nombre de persos différents qu’il possède de cet anime, toutes raretés confondues (chaque membre a son propre palier, sur chaque anime). Les bonus ne valent que sur cet anime-là. Les primes 🎁 sont données une seule fois par palier et par anime ; les autres bonus durent tant que le membre garde le palier (il peut redescendre après une fusion ou un échange). Le n°1 de chaque anime, s’il a au moins le premier palier, a la couronne 👑. Un seuil à 0 désactive le palier ; un bonus à 0 le retire.' | t }}</p>
      <table class="list">
        <thead>
          <tr>
            <th></th>
            @for (tier of overview()?.tiers; track tier.key) {
              <th>{{ tier.emoji }} {{ i18n.language() === 'en' ? tier.labelEn : tier.label }}</th>
            }
          </tr>
        </thead>
        <tbody>
          @for (b of tierBonuses; track b.key) {
            <tr>
              <td>
                <strong>{{ b.label | t }}</strong><br />
                <small>{{ b.hint | t }}</small>
              </td>
              @for (tier of overview()?.tiers; track tier.key) {
                <td class="nowrap">
                  {{ b.sign }}<input type="number" min="0" style="width: 80px" [(ngModel)]="tiers[tierKey(tier.key, b.key)]" />
                  <span class="muted">{{ b.unit | t }}</span>
                </td>
              }
            </tr>
          }
        </tbody>
      </table>
      <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
    </section>
  `,
})
export class GachaTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly i18n = inject(I18n);
  protected readonly overview = signal<GachaOverview | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected cooldown = 60;
  protected rolls = 5;
  /** XP par rareté (réglages xpCommon, xpRare… du module gacha) */
  protected xp: Record<string, number> = {};
  /** Chance (%) de chaque rareté (réglages chanceCommon… du module gacha) */
  protected chance: Record<string, number> = {};
  protected readonly claimFields = CLAIM_FIELDS;
  protected claim: Record<string, number> = {};
  protected readonly tierBonuses = TIER_BONUSES;
  protected readonly tierKey = tierKey;
  /** Seuils et bonus des paliers (réglages tierBronzeCount… du module gacha) */
  protected tiers: Record<string, number> = {};

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (!id) return;
      void this.api.options<GachaOptions>(id, 'gacha').then((o) => this.read(o));
      this.api.gacha(id).then(
        (overview) => this.overview.set(overview),
        (error) => this.message.set({ ok: false, text: errorMessage(error) }),
      );
    });
  }

  protected label(rarity: GachaRarity): string {
    return this.i18n.language() === 'en' ? rarity.labelEn : rarity.label;
  }

  /** Somme des chances, arrondie au centième (0,25 + 63,75 sans erreur de virgule) */
  protected chanceTotal(): number {
    return RARITY_KEYS.reduce((sum, key) => sum + Math.round(Number(this.chance[key] ?? 0) * 100), 0) / 100;
  }

  private read(options: GachaOptions) {
    this.cooldown = options.cooldownMinutes;
    this.rolls = options.rollsPerCooldown;
    this.xp = Object.fromEntries(RARITY_KEYS.map((key) => [key, options[xpKey(key)]]));
    this.chance = Object.fromEntries(RARITY_KEYS.map((key) => [key, options[chanceKey(key)]]));
    this.claim = Object.fromEntries(CLAIM_FIELDS.map((f) => [f.key, options[f.key]]));
    this.tiers = Object.fromEntries(this.tierOptionKeys().map((key) => [key, options[key]]));
  }

  private tierOptionKeys(): string[] {
    return TIER_KEYS.flatMap((tier) => TIER_BONUSES.map((b) => tierKey(tier, b.key)));
  }

  async save() {
    try {
      const values: Record<string, number> = { cooldownMinutes: Number(this.cooldown), rollsPerCooldown: Number(this.rolls) };
      for (const key of RARITY_KEYS) values[xpKey(key)] = Number(this.xp[key]);
      for (const key of RARITY_KEYS) values[chanceKey(key)] = Number(this.chance[key]);
      for (const f of CLAIM_FIELDS) values[f.key] = Number(this.claim[f.key]);
      for (const key of this.tierOptionKeys()) values[key] = Number(this.tiers[key] ?? 0);
      this.read(await this.api.saveOptions<GachaOptions>(this.store.id(), 'gacha', values));
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
