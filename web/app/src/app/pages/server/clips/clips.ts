import { Component, computed, inject } from '@angular/core';

import { GuildStore } from '../../../core/guild-store';
import { TranslatePipe } from '../../../core/i18n';
import { ClipsPage } from '../../clips/clips';

/**
 * Onglet Clips : poster un clip Medal directement (le même lecteur que la page membre).
 * Module, salon et limites se règlent dans l'onglet Général.
 */
@Component({
  selector: 'app-server-clips',
  imports: [ClipsPage, TranslatePipe],
  templateUrl: './clips.html',
  styleUrl: './clips.scss',
})
export class ClipsTab {
  protected readonly store = inject(GuildStore);

  /** Jamais configuré : le bot considère tous les modules comme actifs. */
  protected readonly enabled = computed(() => {
    const modules = this.store.details()?.settings?.modules;
    return modules ? modules.includes('clips') : true;
  });
}
