import { DecimalPipe } from '@angular/common';
import { Component, effect, inject, input, signal } from '@angular/core';

import { ApiService, errorMessage } from '../../core/api.service';
import { TranslatePipe } from '../../core/i18n';
import { PublicLeaderboard, guildIcon } from '../../core/models';

/** Classement public d'un serveur : page partageable, sans connexion (si le serveur l'a activé). */
@Component({
  selector: 'app-public-leaderboard',
  imports: [DecimalPipe, TranslatePipe],
  templateUrl: './leaderboard.html',
  styleUrl: './leaderboard.scss',
})
export class PublicLeaderboardPage {
  private readonly api = inject(ApiService);
  protected readonly icon = guildIcon;

  /** :id de l'URL */
  readonly id = input.required<string>();

  protected readonly board = signal<PublicLeaderboard | null>(null);
  protected readonly error = signal<string | null>(null);

  constructor() {
    effect(() => {
      this.board.set(null);
      this.error.set(null);
      this.api.publicLeaderboard(this.id()).then(
        (board) => this.board.set(board),
        (error) => this.error.set(errorMessage(error)),
      );
    });
  }

  protected medal(rank: number): string {
    return ['🥇', '🥈', '🥉'][rank - 1] ?? `#${rank}`;
  }
}
