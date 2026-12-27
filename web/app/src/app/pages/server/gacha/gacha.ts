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
  styles: ['.spaced { margin-top: 20px; }'],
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
  }

  async save() {
    try {
      const values: Record<string, number> = { cooldownMinutes: Number(this.cooldown), rollsPerCooldown: Number(this.rolls) };
      for (const key of RARITY_KEYS) values[xpKey(key)] = Number(this.xp[key]);
      for (const key of RARITY_KEYS) values[chanceKey(key)] = Number(this.chance[key]);
      for (const f of CLAIM_FIELDS) values[f.key] = Number(this.claim[f.key]);
      this.read(await this.api.saveOptions<GachaOptions>(this.store.id(), 'gacha', values));
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
