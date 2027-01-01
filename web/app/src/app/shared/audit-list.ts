import { DatePipe } from '@angular/common';
import { Component, input } from '@angular/core';

import { TranslatePipe } from '../core/i18n';
import { AuditEntry } from '../core/models';

const ACTIONS: Record<string, string> = {
  'settings.update': 'Modules et salons modifiés',
  'bot.leave': 'Bot retiré du serveur',
  'xp.set': 'XP modifiée',
  'xp.reset': "XP d'un membre remise à zéro",
  'xp.reset_all': 'XP de tout le serveur remise à zéro',
  'coins.set': "Solde d'un membre modifié",
  'economy.reset': "Économie d'un membre remise à zéro",
  'economy.reset_all': 'Économie de tout le serveur remise à zéro',
  'gacha.reset': "Gacha d'un membre remis à zéro",
  'gacha.reset_all': 'Gacha de tout le serveur remis à zéro',
  'timers.reset': "Délais gacha d'un membre remis à zéro",
  'timers.reset_all': 'Délais gacha de tout le serveur remis à zéro',
  'options.games': 'Chances du draft modifiées',
  'draft.update': 'Stats d’un perso du draft modifiées',
  'draft.remove': 'Perso retiré du draft',
  'draft.reset': 'Perso du draft remis à ses stats de départ',
  'level_role.set': 'Récompense de niveau définie',
  'level_role.delete': 'Récompense de niveau supprimée',
  'role_panel.create': 'Panneau de rôles publié',
  'options.xp': 'Réglages XP modifiés',
  'options.welcome': 'Messages de bienvenue modifiés',
  'options.gacha': 'Réglages du gacha modifiés',
  'options.economy': "Réglages de l'économie modifiés",
  'shop.create': 'Article ajouté à la boutique',
  'shop.update': 'Article de la boutique modifié',
  'shop.delete': 'Article retiré de la boutique',
  'options.general': 'Langue du bot modifiée',
  'playlist.create': 'Playlist créée',
  'playlist.rename': 'Playlist renommée',
  'playlist.delete': 'Playlist supprimée',
  'playlist.track_add': 'Morceau ajouté à une playlist',
  'playlist.track_remove': 'Morceau retiré d’une playlist',
  'playlist.import': 'Playlist YouTube importée',
};

const KINDS: Record<string, string> = { gifs: 'GIF', webtoons: 'Webtoon', streamers: 'Streamer' };
const VERBS: Record<string, string> = { create: 'ajouté(e)', update: 'modifié(e)', delete: 'supprimé(e)' };

/** Libellé lisible d'une action du journal. */
export function actionLabel(action: string): string {
  if (ACTIONS[action]) return ACTIONS[action];
  const [kind, verb] = action.split('.');
  return KINDS[kind] && VERBS[verb] ? `${KINDS[kind]} ${VERBS[verb]}` : action;
}

/** Liste des changements (journal d'audit). */
@Component({
  selector: 'app-audit-list',
  imports: [DatePipe, TranslatePipe],
  template: `
    <table class="list">
      <tbody>
        @for (entry of entries(); track entry.id) {
          <tr>
            <td class="muted nowrap">{{ entry.createdAt | date: 'dd/MM/yy HH:mm' }}</td>
            @if (showGuild()) {
              <td>{{ entry.guildName ?? entry.guildId }}</td>
            }
            <td>
              <strong>{{ label(entry.action) | t }}</strong>
              <div class="muted details">{{ details(entry) }}</div>
            </td>
            <td class="nowrap">
              {{ entry.actorName ?? ('Inconnu' | t) }}
              <span class="badge" [class.accent]="entry.source === 'site'">{{ entry.source === 'site' ? 'Site' : 'Discord' }}</span>
            </td>
          </tr>
        } @empty {
          <tr><td class="muted">{{ 'Aucun changement enregistré.' | t }}</td></tr>
        }
      </tbody>
    </table>
  `,
  styles: `.nowrap { white-space: nowrap; } .details { font-size: 12px; word-break: break-word; }`,
})
export class AuditList {
  readonly entries = input.required<AuditEntry[]>();
  readonly showGuild = input(false);
  protected readonly label = actionLabel;

  protected details(entry: AuditEntry): string {
    return Object.entries(entry.details ?? {})
      .map(([key, value]) => `${key} : ${Array.isArray(value) ? value.join(', ') : typeof value === 'object' ? JSON.stringify(value) : value}`)
      .join(' · ');
  }
}
