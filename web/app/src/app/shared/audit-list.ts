import { DatePipe } from '@angular/common';
import { Component, input } from '@angular/core';

import { AuditEntry } from '../core/models';

const ACTIONS: Record<string, string> = {
  'settings.update': 'Modules et salons modifiés',
  'bot.leave': 'Bot retiré du serveur',
  'xp.set': 'XP modifiée',
  'level_role.set': 'Récompense de niveau définie',
  'level_role.delete': 'Récompense de niveau supprimée',
  'role_panel.create': 'Panneau de rôles publié',
  'options.xp': 'Réglages XP modifiés',
  'options.welcome': 'Messages de bienvenue modifiés',
};

const KINDS: Record<string, string> = { gifs: 'GIF', webtoons: 'Webtoon', streamers: 'Streamer', help: "Entrée d'aide" };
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
  imports: [DatePipe],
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
              <strong>{{ label(entry.action) }}</strong>
              <div class="muted details">{{ details(entry) }}</div>
            </td>
            <td class="nowrap">
              {{ entry.actorName ?? 'Inconnu' }}
              <span class="badge" [class.accent]="entry.source === 'site'">{{ entry.source === 'site' ? 'Site' : 'Discord' }}</span>
            </td>
          </tr>
        } @empty {
          <tr><td class="muted">Aucun changement enregistré.</td></tr>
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
