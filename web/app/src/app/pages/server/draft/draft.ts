import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { DraftCharacter, DraftRarity, DraftSearchResult, DraftStat } from '../../../core/models';

const MIN_CHARACTERS = 12; // deux équipes de 5 + une passe chacun (bot : cogs/games/draft/rules.py MIN_POOL)
const NEW_STAT = 5;
const NEW_RARITY = 'epic'; // perso ajouté : rareté à ajuster (le classement AniList n'est pas donné par la recherche)

/** mythic → draftWeightMythic (réglages du module games, lus par le bot dans cogs/games/draft/pool.py) */
const weightKey = (rarity: string) => `draftWeight${rarity[0].toUpperCase()}${rarity.slice(1)}`;

/** Onglet Draft : persos du /draft à l'aveugle et leurs stats (1 à 10), corrigées ou ajoutées pour ce serveur. */
@Component({
  selector: 'app-server-draft',
  imports: [FormsModule, TranslatePipe],
  templateUrl: './draft.html',
  styleUrl: './draft.scss',
})
export class DraftTab {
  private readonly api = inject(ApiService);
  private readonly i18n = inject(I18n);
  protected readonly store = inject(GuildStore);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);
  protected readonly stats = signal<DraftStat[]>([]);
  protected readonly characters = signal<DraftCharacter[]>([]);
  protected readonly rarities = signal<DraftRarity[]>([]);
  /** Poids de tirage par rareté (un perso de poids 6 tombe 6 fois plus qu'un perso de poids 1) */
  protected readonly weights = signal<Record<string, number>>({});
  protected readonly filter = signal('');
  protected readonly showRemoved = signal(false);
  protected readonly results = signal<DraftSearchResult[]>([]);
  protected readonly searching = signal(false);
  protected readonly minimum = MIN_CHARACTERS;
  protected search = '';
  /** Perso choisi dans la recherche, en train de recevoir sa rareté et ses stats avant d'être ajouté */
  protected readonly adding = signal<(DraftSearchResult & { rarity: string; stats: Record<string, number> }) | null>(null);

  protected readonly enabled = computed(() => {
    const settings = this.store.details()?.settings;
    return !settings || settings.modules.includes('games');
  });
  protected readonly active = computed(() => this.characters().filter((c) => !c.removed).length);
  /** Par rareté : nombre de persos en jeu et chance qu'un perso tiré soit de cette rareté */
  protected readonly odds = computed(() => {
    const inGame = this.characters().filter((c) => !c.removed);
    const weights = this.weights();
    const rows = this.rarities().map((r) => {
      const count = inGame.filter((c) => c.rarity === r.key).length;
      return { ...r, count, mass: count * Math.max(0, Number(weights[r.key] ?? 0)) };
    });
    const total = rows.reduce((sum, r) => sum + r.mass, 0);
    return rows.map((r) => ({ ...r, percent: total ? Math.round((r.mass / total) * 1000) / 10 : 0 }));
  });
  protected readonly shown = computed(() => {
    const text = this.filter().trim().toLowerCase();
    return this.characters()
      .filter((c) => this.showRemoved() || !c.removed)
      .filter((c) => !text || `${c.name} ${c.anime ?? ''}`.toLowerCase().includes(text))
      .sort((a, b) => Number(a.removed) - Number(b.removed) || this.total(b) - this.total(a));
  });

  constructor() {
    effect(() => {
      const id = this.store.id();
      if (id) void this.load(id);
    });
  }

  private async load(id: string) {
    try {
      const [data, options] = await Promise.all([this.api.draft(id), this.api.options<Record<string, number>>(id, 'games')]);
      this.stats.set(data.stats);
      this.rarities.set(data.rarities);
      this.characters.set(data.characters);
      this.weights.set(Object.fromEntries(data.rarities.map((r) => [r.key, Number(options[weightKey(r.key)] ?? 1)])));
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  protected rarityLabel(rarity: DraftRarity): string {
    return `${rarity.emoji} ${this.i18n.language() === 'en' ? rarity.labelEn : rarity.label}`;
  }

  protected setWeight(rarity: string, value: number) {
    this.weights.update((weights) => ({ ...weights, [rarity]: Number(value) }));
  }

  async saveWeights() {
    try {
      const values = Object.fromEntries(Object.entries(this.weights()).map(([key, value]) => [weightKey(key), Number(value)]));
      const saved = await this.api.saveOptions<Record<string, number>>(this.store.id(), 'games', values);
      this.weights.set(Object.fromEntries(this.rarities().map((r) => [r.key, Number(saved[weightKey(r.key)])])));
      this.message.set({ ok: true, text: 'Chances enregistrées : elles comptent dès la prochaine partie.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  protected label(stat: DraftStat): string {
    return `${stat.emoji} ${this.i18n.language() === 'en' ? stat.en : stat.fr}`;
  }

  protected total(character: DraftCharacter): number {
    return Object.values(character.stats).reduce((sum, value) => sum + Number(value), 0);
  }

  private replace(character: DraftCharacter) {
    this.characters.update((list) => {
      const others = list.filter((c) => c.id !== character.id);
      return [character, ...others];
    });
  }

  async save(character: DraftCharacter, removed = false) {
    try {
      const stats = Object.fromEntries(Object.entries(character.stats).map(([key, value]) => [key, Number(value)]));
      this.replace(await this.api.saveDraftCharacter(this.store.id(), { id: character.id, rarity: character.rarity, stats, removed }));
      this.message.set({ ok: true, text: removed ? 'Perso retiré du draft.' : 'Stats enregistrées : elles comptent dès la prochaine partie.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  async reset(character: DraftCharacter) {
    try {
      await this.api.resetDraftCharacter(this.store.id(), character.id);
      await this.load(this.store.id());
      this.message.set({ ok: true, text: character.base ? 'Stats de départ remises.' : 'Perso supprimé du draft.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  async find() {
    if (this.search.trim().length < 2) return;
    this.searching.set(true);
    try {
      this.results.set(await this.api.searchDraft(this.store.id(), this.search.trim()));
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    } finally {
      this.searching.set(false);
    }
  }

  protected inDraft(id: number): boolean {
    return this.characters().some((c) => c.id === id && !c.removed);
  }

  /** Ouvre le formulaire d'ajout : rareté et stats à choisir avant d'ajouter le perso */
  pick(result: DraftSearchResult) {
    this.adding.set({ ...result, rarity: NEW_RARITY, stats: Object.fromEntries(this.stats().map((s) => [s.key, NEW_STAT])) });
  }

  async add() {
    const character = this.adding();
    if (!character) return;
    const stats = Object.fromEntries(Object.entries(character.stats).map(([key, value]) => [key, Number(value)]));
    try {
      this.replace(await this.api.saveDraftCharacter(this.store.id(), { ...character, stats, removed: false }));
      this.adding.set(null);
      this.results.set([]);
      this.filter.set(character.name);
      this.message.set({ ok: true, text: 'Perso ajouté au draft : il peut tomber dès la prochaine partie.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
