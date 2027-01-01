import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { MemberRow } from '../../../core/models';

type Kind = 'xp' | 'economy' | 'gacha' | 'timers';

/** Ce que chaque remise à zéro efface et garde (mêmes règles que /xp reset, /pieces reset, /resetgacha et /resetdelais).
 * light : rien n'est perdu, un simple « OK » suffit même pour tout le serveur. */
const RESETS: { kind: Kind; title: string; erases: string; keeps: string; light?: boolean }[] = [
  {
    kind: 'xp',
    title: '⭐ XP et niveaux',
    erases: 'XP et niveau ; les rôles de niveau sont retirés.',
    keeps: 'Pièces, objets, collection gacha.',
  },
  {
    kind: 'economy',
    title: '🪙 Économie',
    erases: 'Pièces, série /daily, objets en réserve (boucliers, tours de roue, Double ou rien, lancers /gacha…), boosts et historique des gains.',
    keeps: 'Couleur de pseudo, crime, badges, affiche dorée, collection gacha.',
  },
  {
    kind: 'gacha',
    title: '🎴 Gacha',
    erases: 'Tous les persos (ils redeviennent libres), ventes au marché, trios récompensés, tirages et délai de claim.',
    keeps: 'Pièces, XP et niveau, objets en réserve (lancers /gacha gratuits compris).',
  },
  {
    kind: 'timers',
    title: '⏱️ Délais gacha',
    erases: 'Le temps d’attente des tirages /gacha et du claim : ils sont disponibles tout de suite.',
    keeps: 'Tous les persos, lancers /gacha gratuits, pièces, XP.',
    light: true,
  },
];

/** Onglet Remises à zéro : visible et utilisable seulement par le propriétaire du serveur. Fait par le bot. */
@Component({
  selector: 'app-server-resets',
  imports: [FormsModule, TranslatePipe],
  templateUrl: './resets.html',
  styleUrl: './resets.scss',
})
export class ResetsTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  private readonly i18n = inject(I18n);
  protected readonly resets = RESETS;

  /** Membre visé, ou null : tout le serveur */
  protected readonly target = signal<MemberRow | null>(null);
  protected readonly everyone = signal(false);
  protected readonly search = signal('');
  protected readonly found = signal<MemberRow[]>([]);
  protected readonly busy = signal(false);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);

  async find() {
    const text = this.search().trim();
    if (!text) return this.found.set([]);
    try {
      this.found.set((await this.api.members(this.store.id(), text, 0)).members.slice(0, 10));
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }

  protected pick(member: MemberRow | null): void {
    this.target.set(member);
    this.everyone.set(member === null);
    this.found.set([]);
    this.search.set('');
  }

  async reset(kind: Kind) {
    const t = (text: string, values: Record<string, string | number> = {}) => this.i18n.t(text, values);
    const { title: rawTitle, light } = RESETS.find((r) => r.kind === kind)!;
    const title = t(rawTitle);
    const member = this.target();
    const server = this.store.details()?.guild.name ?? '';

    if (light) {
      const who = member ? member.name : t('Tout le serveur');
      if (!confirm(t('{reset} : remettre à zéro pour {name} ?', { reset: title, name: who }))) return;
    } else if (member) {
      if (!confirm(t('{reset} : remettre à zéro {name} ? C’est définitif.', { reset: title, name: member.name }))) return;
    } else {
      // Tout le serveur : il faut écrire son nom pour confirmer
      const typed = prompt(t('{reset} pour TOUT le serveur, définitivement. Écris « {server} » pour confirmer :', { reset: title, server }));
      if (typed === null) return;
      if (typed.trim() !== server) {
        this.message.set({ ok: false, text: 'Nom du serveur incorrect : rien n’a été modifié.' });
        return;
      }
    }

    this.busy.set(true);
    try {
      const { count } = await this.api.reset(this.store.id(), kind, member?.id ?? null);
      this.message.set({ ok: true, text: t('{reset} : remise à zéro faite ({count} membre(s) concerné(s)).', { reset: title, count }) });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    } finally {
      this.busy.set(false);
    }
  }
}
