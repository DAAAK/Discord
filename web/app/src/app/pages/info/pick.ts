import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { TranslatePipe } from '../../core/i18n';
import { MemberServer } from '../../core/models';

/**
 * Lien « 📖 Infos du serveur » du haut du site : choisir le serveur dont on veut voir les infos.
 * Un seul serveur : on y va directement.
 */
@Component({
  selector: 'app-info-pick-page',
  imports: [RouterLink, TranslatePipe],
  template: `
    <h1>{{ '📖 Infos du serveur' | t }}</h1>
    @if (error(); as e) {
      <p class="badge danger">{{ e | t }}</p>
    } @else if (servers(); as list) {
      @if (list.length) {
        <p class="muted">{{ 'Choisis un serveur pour voir ses cartes, son gacha, sa boutique, ses récompenses et ses dieux.' | t }}</p>
        <div class="servers">
          @for (s of list; track s.id) {
            <a class="panel server" [routerLink]="['/info', s.id]">
              @if (s.icon) {
                <img class="guild-icon" [src]="s.icon" alt="" />
              } @else {
                <div class="guild-icon">{{ s.name[0] }}</div>
              }
              <strong>{{ s.name }}</strong>
            </a>
          }
        </div>
      } @else {
        <p class="muted">{{ "Tu n'es sur aucun serveur où le bot est installé." | t }}</p>
      }
    } @else {
      <p class="muted">{{ 'Chargement…' | t }}</p>
    }
  `,
  styles: `
    .servers { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 14px; }
    .server { display: flex; flex-direction: column; align-items: center; gap: 10px; color: inherit; text-decoration: none; }
    .server:hover { border-color: var(--accent); }
  `,
})
export class InfoPickPage {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  protected readonly servers = signal<MemberServer[] | null>(null);
  protected readonly error = signal<string | null>(null);

  constructor() {
    this.api.myServers().then(
      (servers) => {
        if (servers.length === 1) {
          void this.router.navigate(['/info', servers[0].id], { replaceUrl: true });
          return;
        }
        this.servers.set(servers);
      },
      (error) => this.error.set(errorMessage(error)),
    );
  }
}
