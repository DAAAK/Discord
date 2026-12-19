import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';
import { roleColor } from '../../../core/models';

/** Onglet Rôles : panneaux de rôles en libre-service (boutons). */
@Component({
  selector: 'app-server-roles',
  imports: [FormsModule, RouterLink, TranslatePipe],
  template: `
    @if (message(); as m) {
      <p class="badge" [class.ok]="m.ok" [class.danger]="!m.ok">{{ m.text | t }}</p>
    }

    <div class="columns">
      <section class="panel">
        <h2>{{ 'Nouveau panneau de rôles' | t }}</h2>
        <p class="muted">{{ 'Les membres cliquent sur un bouton pour prendre ou rendre le rôle.' | t }}</p>

        <label class="field"><span>{{ 'Salon' | t }}</span>
          <select [(ngModel)]="channelId">
            <option value="" disabled>{{ 'Choisir…' | t }}</option>
            @for (c of store.details()?.channels; track c.id) {
              <option [value]="c.id">#{{ c.name }}</option>
            }
          </select>
        </label>
        <label class="field"><span>{{ 'Titre' | t }}</span><input type="text" maxlength="256" [(ngModel)]="title" /></label>
        <label class="field"><span>{{ 'Description (optionnel)' | t }}</span><textarea [(ngModel)]="description"></textarea></label>

        <div class="field">
          <span>Rôles ({{ selected().size }}/25)</span>
          <div class="chips">
            @for (role of assignable(); track role.id) {
              <button class="chip" [class.on]="selected().has(role.id)" (click)="toggle(role.id)">
                <span [style.color]="selected().has(role.id) ? 'white' : roleColor(role)">●</span> {{ role.name }}
              </button>
            } @empty {
              <span class="muted">{{ 'Aucun rôle donnable : place le rôle du bot au-dessus des rôles voulus.' | t }}</span>
            }
          </div>
        </div>

        <button class="btn" [disabled]="!channelId || !title.trim() || !selected().size" (click)="publish()">{{ 'Publier' | t }}</button>
      </section>

      <section class="panel">
        <h2>{{ 'Récompenses de niveau' | t }}</h2>
        <p class="muted">{{ "Les rôles donnés automatiquement selon le niveau se règlent dans l'onglet" | t }}
          <a routerLink="../xp">{{ 'XP' | t }}</a>.</p>
        <h2 style="margin-top: 20px">{{ 'Depuis Discord' | t }}</h2>
        <p class="muted"><code>/role-panel</code> {{ "(jusqu'à 5 rôles)," | t }} <code>/level-role-add</code>, <code>/level-roles</code>.</p>
      </section>
    </div>
  `,
})
export class RolesTab {
  private readonly api = inject(ApiService);
  protected readonly store = inject(GuildStore);
  protected readonly roleColor = roleColor;
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);

  protected channelId = '';
  protected title = 'Choisis tes rôles';
  protected description = '';
  protected readonly selected = signal<Set<string>>(new Set());

  protected readonly assignable = computed(() => this.store.details()?.roles.filter((r) => r.assignable) ?? []);

  protected toggle(id: string) {
    const next = new Set(this.selected());
    if (next.has(id)) {
      next.delete(id);
    } else if (next.size < 25) {
      next.add(id);
    }
    this.selected.set(next);
  }

  async publish() {
    try {
      await this.api.createRolePanel(this.store.id(), {
        channelId: this.channelId,
        title: this.title,
        description: this.description,
        roleIds: [...this.selected()],
      });
      this.selected.set(new Set());
      this.message.set({ ok: true, text: 'Panneau publié dans le salon.' });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    }
  }
}
