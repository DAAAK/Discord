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
  { key: 'claimCooldownMinutes', label: 'Délai entre deux claims (minutes)', hint: 'Après avoir claim un perso, un membre attend ce délai avant d’en claim un autre. 0 = pas de délai.', max: 10080 },
  { key: 'takenOwnerCoins', label: 'Pièces pour le propriétaire', hint: 'Quand /gacha tire un perso déjà pris, son propriétaire gagne ces pièces (économie active).', max: 1000000 },
  { key: 'takenRollerCoins', label: 'Pièces de consolation', hint: 'Pour celui qui a tiré un perso déjà pris (économie active).', max: 1000000 },
  { key: 'trioCoins', label: 'Bonus du trio légendaire', hint: 'Une fois par anime : quand un membre réunit les 3 persos les plus populaires d’un même anime (économie active). 0 = pas de bonus.', max: 1000000 },
];

/** xpCommon, xpRare… */
function xpKey(rarity: string): string {
  return 'xp' + rarity[0].toUpperCase() + rarity.slice(1);
}

/** Onglet Gacha : tirages par période, raretés (chances et XP), meilleurs collectionneurs. */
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
        <p class="muted">{{ 'Chaque perso n’existe qu’une fois sur le serveur. Sous /gacha, le lanceur a 10 s de priorité pour cliquer sur Claim, puis n’importe qui peut le prendre (60 s en tout).' | t }}</p>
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
        <table class="list">
          <thead><tr><th>{{ 'Rareté' | t }}</th><th>{{ 'Chance' | t }}</th><th>{{ 'Popularité' | t }}</th><th>XP</th></tr></thead>
          <tbody>
            @for (r of overview()?.rarities; track r.key) {
              <tr>
                <td><span [style.color]="r.color">{{ r.emoji }} {{ '★'.repeat(r.stars) }}</span> {{ label(r) }}</td>
                <td>{{ r.chance }} %</td>
                <td class="muted">{{ 'n°{from} à {to}' | t: { from: r.ranks[0], to: r.ranks[1] } }}</td>
                <td><input type="number" min="0" style="width: 90px" [(ngModel)]="xp[r.key]" /></td>
              </tr>
            }
          </tbody>
        </table>
        <button class="btn" (click)="save()">{{ 'Enregistrer' | t }}</button>
      </section>
    </div>

    <section class="panel" style="margin-top: 20px">
      <h2>{{ 'Meilleurs collectionneurs' | t }}</h2>
      @if (overview(); as o) {
        @if (o.collectors.length) {
          <table class="list">
            <thead><tr><th>#</th><th>{{ 'Membre' | t }}</th><th>{{ 'Persos' | t }}</th><th>{{ 'Meilleur perso' | t }}</th></tr></thead>
            <tbody>
              @for (c of o.collectors; track c.userId; let i = $index) {
                <tr>
                  <td>{{ i + 1 }}</td>
                  <td><a [href]="'/u/' + store.id() + '/' + c.userId" target="_blank" rel="noopener">{{ c.userName ?? c.userId }}</a></td>
                  <td>{{ c.unique }}</td>
                  <td>{{ rarityEmoji(c.bestRarity) }} {{ c.bestName }}</td>
                </tr>
              }
            </tbody>
          </table>
        } @else {
          <p class="muted">{{ "Personne n'a encore tiré de perso : lancez /gacha sur Discord !" | t }}</p>
        }
      } @else {
        <p class="muted">{{ 'Chargement…' | t }}</p>
      }
    </section>

    @if (overview(); as o) {
      <div class="columns spaced">
        <section class="panel">
          <h2>💎 {{ 'Valeur de collection' | t }}</h2>
          <p class="muted">{{ 'Chaque perso rapporte des points selon sa rareté : {points}. Aussi sur Discord avec /top-gacha.' | t: { points: pointsText() } }}</p>
          @if (o.value.length) {
            <table class="list">
              <thead><tr><th>#</th><th>{{ 'Membre' | t }}</th><th>{{ 'Points' | t }}</th><th>{{ 'Persos' | t }}</th></tr></thead>
              <tbody>
                @for (v of o.value; track v.userId; let i = $index) {
                  <tr>
                    <td>{{ i + 1 }}</td>
                    <td><a [href]="'/u/' + store.id() + '/' + v.userId" target="_blank" rel="noopener">{{ v.userName ?? v.userId }}</a></td>
                    <td><strong>{{ v.value.toLocaleString(i18n.locale()) }}</strong></td>
                    <td>{{ v.cards }}</td>
                  </tr>
                }
              </tbody>
            </table>
          } @else {
            <p class="muted">{{ "Personne n'est encore classé." | t }}</p>
          }
        </section>

        <section class="panel">
          <h2>👑 {{ 'Trios légendaires réunis' | t }}</h2>
          <p class="muted">{{ 'Les 3 persos les plus populaires d’un même anime. Un trio compte une fois, même si un perso est échangé ensuite.' | t }}</p>
          @if (o.trios.length) {
            <table class="list">
              <thead><tr><th>#</th><th>{{ 'Membre' | t }}</th><th>{{ 'Trios' | t }}</th><th>{{ 'Animes' | t }}</th></tr></thead>
              <tbody>
                @for (r of o.trios; track r.userId; let i = $index) {
                  <tr>
                    <td>{{ i + 1 }}</td>
                    <td><a [href]="'/u/' + store.id() + '/' + r.userId" target="_blank" rel="noopener">{{ r.userName ?? r.userId }}</a></td>
                    <td><strong>{{ r.trios }}</strong></td>
                    <td class="muted">{{ r.animes.join(', ') }}</td>
                  </tr>
                }
              </tbody>
            </table>
          } @else {
            <p class="muted">{{ "Personne n'a encore réuni de trio." | t }}</p>
          }
        </section>
      </div>
    }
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

  /** « ⚪ 1 · 🔵 3 · … » : points de chaque rareté */
  protected pointsText(): string {
    return (this.overview()?.rarities ?? []).map((r) => `${r.emoji} ${r.points ?? 1}`).join(' · ');
  }

  protected rarityEmoji(key: string): string {
    return this.overview()?.rarities.find((r) => r.key === key)?.emoji ?? '';
  }

  private read(options: GachaOptions) {
    this.cooldown = options.cooldownMinutes;
    this.rolls = options.rollsPerCooldown;
    this.xp = Object.fromEntries(RARITY_KEYS.map((key) => [key, options[xpKey(key)]]));
    this.claim = Object.fromEntries(CLAIM_FIELDS.map((f) => [f.key, options[f.key]]));
  }

  async save() {
    try {
      const values: Record<string, number> = { cooldownMinutes: Number(this.cooldown), rollsPerCooldown: Number(this.rolls) };
      for (const key of RARITY_KEYS) values[xpKey(key)] = Number(this.xp[key]);
      for (const f of CLAIM_FIELDS) values[f.key] = Number(this.claim[f.key]);
      this.read(await this.api.saveOptions<GachaOptions>(this.store.id(), 'gacha', values));
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
