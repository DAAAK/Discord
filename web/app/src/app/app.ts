import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { ApiService } from './core/api.service';
import { I18n, TranslatePipe } from './core/i18n';
import { userAvatar } from './core/models';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, TranslatePipe],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  protected readonly api = inject(ApiService);
  protected readonly i18n = inject(I18n);
  private readonly router = inject(Router);
  protected readonly avatar = userAvatar;

  async logout(): Promise<void> {
    await this.api.logout();
    await this.router.navigate(['/']);
  }
}
