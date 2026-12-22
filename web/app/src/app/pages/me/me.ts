import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { TranslatePipe } from '../../core/i18n';
import { MemberServer } from '../../core/models';

/**
 * « Mon profil » : mon /profile sur chacun de mes serveurs où se trouve le bot.
 * Un seul serveur : on y va directement.
 */
@Component({
  selector: 'app-me-page',
  imports: [RouterLink, TranslatePipe],
  template: `
    <h1>{{ 'Mon profil' | t }}</h1>
    @if (error(); as e) {
      <p class="badge danger">{{ e | t }}</p>
    } @else if (servers(); as list) {
      @if (list.length) {
        <p class="muted">{{ 'Choisis un serveur pour voir ta carte, ton niveau et ta collection.' | t }}</p>
        <div class="servers">
          @for (s of list; track s.id) {
            <div class="panel server">
              @if (s.icon) {
                <img class="guild-icon" [src]="s.icon" alt="" />
              } @else {
                <div class="guild-icon">{{ s.name[0] }}</div>
              }
              <strong>{{ s.name }}</strong>
              <div class="row-actions">
                <a class="btn small" [routerLink]="['/u', s.id, myId]">{{ 'Mon profil' | t }}</a>
                <a class="btn small secondary" [routerLink]="['/members', s.id]">{{ '👥 Membres' | t }}</a>
                <a class="btn small secondary" [routerLink]="['/market', s.id]">{{ '🏪 Marché' | t }}</a>
                <a class="btn small secondary" [routerLink]="['/best', s.id]">{{ '🏆 Meilleures cartes' | t }}</a>
              </div>
            </div>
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
    .servers { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; }
    .server { display: flex; flex-direction: column; align-items: center; gap: 10px; text-align: center; }
  `,
})
export class MePage {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  protected readonly servers = signal<MemberServer[] | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly myId = this.api.me()?.user.id ?? '';

  constructor() {
    this.api.myServers().then(
      (servers) => {
        if (servers.length === 1) {
          void this.router.navigate(['/u', servers[0].id, this.myId], { replaceUrl: true });
          return;
        }
        this.servers.set(servers);
      },
      (error) => this.error.set(errorMessage(error)),
    );
  }
}
