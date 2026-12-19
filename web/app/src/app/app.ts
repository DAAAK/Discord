import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterOutlet } from '@angular/router';

import { ApiService } from './core/api.service';
import { userAvatar } from './core/models';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  protected readonly api = inject(ApiService);
  private readonly router = inject(Router);
  protected readonly avatar = userAvatar;

  async logout(): Promise<void> {
    await this.api.logout();
    await this.router.navigate(['/']);
  }
}
