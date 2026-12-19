import { Component, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { GachaOverview, GachaRarity } from '../../../core/models';

const RARITY_KEYS = ['common', 'rare', 'epic', 'legendary', 'mythic'];
type GachaOptions = { cooldownMinutes: number } & Record<string, number>;

/** xpCommon, xpRare… */
function xpKey(rarity: string): string {
  return 'xp' + rarity[0].toUpperCase() + rarity.slice(1);
}

/** Onglet Gacha : délai entre deux tirages, raretés (chances et XP), meilleurs collectionneurs. */
@Component({
  selector: 'app-server-gacha',
  imports: [FormsModule, TranslatePipe],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text | t }}</p>
    }
    <div class="columns">
      <section class="panel">
        <h2>{{ 'Réglages' | t }}</h2>
        <p class="muted">{{ "Avec /gacha, chaque membre tire un perso d'anime au hasard parmi les {count} plus populaires d'AniList." | t: { count: (overview()?.pool ?? 5000).toLocaleString(i18n.locale()) } }}</p>
        <label class="field">
          <span>{{ 'Délai entre deux tirages (minutes)' | t }}</span>
          <input type="number" min="5" max="1440" [(ngModel)]="cooldown" />
          <small>{{ '60 = un tirage par heure, 120 = toutes les deux heures.' | t }}</small>
        </label>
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
            <thead><tr><th>#</th><th>{{ 'Membre' | t }}</th><th>{{ 'Persos différents' | t }}</th><th>{{ 'Tirages' | t }}</th><th>{{ 'Meilleur perso' | t }}</th></tr></thead>
            <tbody>
              @for (c of o.collectors; track c.userId; let i = $index) {
                <tr>
                  <td>{{ i + 1 }}</td>
                  <td><a [href]="'/u/' + store.id() + '/' + c.userId" target="_blank" rel="noopener">{{ c.userName ?? c.userId }}</a></td>
                  <td>{{ c.unique }}</td>
                  <td>{{ c.rolls }}</td>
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
  `,
})
export class GachaTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly i18n = inject(I18n);
  protected readonly overview = signal<GachaOverview | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected cooldown = 60;
  /** XP par rareté (réglages xpCommon, xpRare… du module gacha) */
  protected xp: Record<string, number> = {};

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

  protected rarityEmoji(key: string): string {
    return this.overview()?.rarities.find((r) => r.key === key)?.emoji ?? '';
  }

  private read(options: GachaOptions) {
    this.cooldown = options.cooldownMinutes;
    this.xp = Object.fromEntries(RARITY_KEYS.map((key) => [key, options[xpKey(key)]]));
  }

  async save() {
    try {
      const values: Record<string, number> = { cooldownMinutes: Number(this.cooldown) };
      for (const key of RARITY_KEYS) values[xpKey(key)] = Number(this.xp[key]);
      this.read(await this.api.saveOptions<GachaOptions>(this.store.id(), 'gacha', values));
      this.message.set({ ok: true, text: 'Réglages enregistrés : le bot les applique tout de suite.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
