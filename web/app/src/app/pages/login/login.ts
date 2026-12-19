import { Component, OnInit, inject } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';

import { ApiService } from '../../core/api.service';

@Component({
  selector: 'app-login',
  template: `
    <section class="panel hero">
      <h1>Gère ton bot Discord</h1>
      <p class="muted">
        Active les modules, choisis les salons, vérifie les permissions du bot
        et retire-le des serveurs où tu n'en veux plus.
      </p>

      @if (error) {
        <p class="badge danger">La connexion a échoué, réessaie.</p>
      }

      <button class="btn" (click)="api.login()">Se connecter avec Discord</button>
      <p class="muted small">Seuls les serveurs où tu as « Gérer le serveur » sont affichés.</p>
    </section>
  `,
  styles: `
    .hero { max-width: 560px; margin: 60px auto; text-align: center; padding: 40px; }
    h1 { margin-top: 0; }
    .btn { margin: 16px 0 8px; font-size: 16px; padding: 12px 22px; }
    .small { font-size: 13px; }
  `,
})
export class LoginPage implements OnInit {
  protected readonly api = inject(ApiService);
  private readonly router = inject(Router);
  protected readonly error = inject(ActivatedRoute).snapshot.queryParamMap.has('error');

  async ngOnInit(): Promise<void> {
    // Déjà connecté : directement à la liste des serveurs.
    if (await this.api.loadMe()) {
      await this.router.navigate(['/servers']);
    }
  }
}
