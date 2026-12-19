import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../../core/api.service';
import { TranslatePipe } from '../../core/i18n';
import { GuildSummary, guildIcon } from '../../core/models';

@Component({
  selector: 'app-servers',
  imports: [RouterLink, TranslatePipe],
  templateUrl: './servers.html',
  styleUrl: './servers.scss',
})
export class ServersPage {
  private readonly api = inject(ApiService);
  protected readonly icon = guildIcon;

  protected readonly guilds = signal<GuildSummary[] | null>(null);
  protected readonly isOwner = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly filter = signal('');

  protected readonly withBot = computed(() => this.visible().filter((g) => g.botPresent));
  protected readonly withoutBot = computed(() => this.visible().filter((g) => !g.botPresent));

  private readonly visible = computed(() => {
    const query = this.filter().toLowerCase();
    return (this.guilds() ?? []).filter((g) => g.name.toLowerCase().includes(query));
  });

  constructor() {
    this.api
      .guilds()
      .then(({ guilds, isOwner }) => {
        this.guilds.set(guilds);
        this.isOwner.set(isOwner);
      })
      .catch(() => this.error.set('Impossible de charger tes serveurs.'));
  }

  protected initials(name: string): string {
    return name.split(/\s+/).map((word) => word[0]).join('').slice(0, 3);
  }
}
