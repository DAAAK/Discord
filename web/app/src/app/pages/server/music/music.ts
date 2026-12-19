import { Component, computed, effect, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../../core/api.service';
import { GuildStore } from '../../../core/guild-store';
import { I18n, TranslatePipe } from '../../../core/i18n';
import { Playlist, Track } from '../../../core/models';

/** Onglet Playlists : les mêmes que /playlist-* sur Discord (créer, renommer, morceaux, import YouTube). */
@Component({
  selector: 'app-server-music',
  imports: [FormsModule, RouterLink, TranslatePipe],
  templateUrl: './music.html',
  styleUrl: './music.scss',
})
export class MusicTab {
  private readonly api = inject(ApiService);
  private readonly i18n = inject(I18n);
  protected readonly store = inject(GuildStore);

  protected readonly playlists = signal<Playlist[]>([]);
  protected readonly selectedId = signal<string | null>(null);
  protected readonly tracks = signal<Track[]>([]);
  protected readonly results = signal<Track[]>([]);
  protected readonly busy = signal<string | null>(null);
  protected readonly message = signal<{ ok: boolean; text: string } | null>(null);

  protected newName = '';
  protected renameTo = '';
  protected query = '';
  protected importUrl = '';

  protected readonly selected = computed(() => this.playlists().find((p) => p.id === this.selectedId()) ?? null);
  protected readonly enabled = computed(() => {
    const settings = this.store.details()?.settings;
    return !settings || settings.modules.includes('music');
  });

  constructor() {
    effect(() => {
      if (this.store.id()) void this.loadPlaylists();
    });
  }

  private async run(label: string, work: () => Promise<string | void>): Promise<void> {
    this.busy.set(label);
    this.message.set(null);
    try {
      const text = await work();
      if (text) this.message.set({ ok: true, text });
    } catch (error) {
      this.message.set({ ok: false, text: errorMessage(error) });
    } finally {
      this.busy.set(null);
    }
  }

  private async loadPlaylists(): Promise<void> {
    this.playlists.set(await this.api.playlists(this.store.id()));
    if (this.selectedId() && !this.selected()) this.select(null);
  }

  protected async select(playlist: Playlist | null): Promise<void> {
    this.selectedId.set(playlist?.id ?? null);
    this.renameTo = playlist?.name ?? '';
    this.results.set([]);
    this.tracks.set(playlist ? await this.api.tracks(this.store.id(), playlist.id) : []);
  }

  /** Après un changement de morceaux : liste + compteurs à jour. */
  private async setTracks(tracks: Track[]): Promise<void> {
    this.tracks.set(tracks);
    this.playlists.set(await this.api.playlists(this.store.id()));
  }

  create = () =>
    this.run('create', async () => {
      const created = await this.api.createPlaylist(this.store.id(), this.newName.trim());
      this.newName = '';
      await this.loadPlaylists();
      await this.select(this.playlists().find((p) => p.id === created.id) ?? null);
      return this.i18n.t('Playlist « {name} » créée.', { name: created.name });
    });

  rename = () =>
    this.run('rename', async () => {
      await this.api.renamePlaylist(this.store.id(), this.selectedId()!, this.renameTo.trim());
      await this.loadPlaylists();
      return 'Playlist renommée.';
    });

  remove = () => {
    const playlist = this.selected();
    if (!playlist) return;
    const question = 'Supprimer la playlist « {name} » et ses {count} morceaux ?';
    if (!confirm(this.i18n.t(question, { name: playlist.name, count: playlist.trackCount }))) return;

    void this.run('delete', async () => {
      await this.api.deletePlaylist(this.store.id(), playlist.id);
      await this.select(null);
      await this.loadPlaylists();
      return 'Playlist supprimée.';
    });
  };

  search = () =>
    this.run('search', async () => {
      this.results.set(await this.api.searchMusic(this.store.id(), this.query.trim()));
      return this.results().length ? undefined : 'Aucun résultat.';
    });

  add = (track: Track) =>
    this.run('add', async () => {
      await this.setTracks(await this.api.addTrack(this.store.id(), this.selectedId()!, track));
      return this.i18n.t('« {title} » ajouté.', { title: track.title });
    });

  removeTrack = (track: Track) =>
    this.run('remove', async () => {
      await this.setTracks(await this.api.removeTrack(this.store.id(), this.selectedId()!, track.id!));
      return undefined;
    });

  move = (index: number, offset: number) => {
    const order = this.tracks().map((t) => t.id!);
    const target = index + offset;
    if (target < 0 || target >= order.length) return;
    [order[index], order[target]] = [order[target], order[index]];

    void this.run('move', async () => {
      this.tracks.set(await this.api.reorderTracks(this.store.id(), this.selectedId()!, order));
      return undefined;
    });
  };

  importFromYoutube = () =>
    this.run('import', async () => {
      const result = await this.api.importPlaylist(this.store.id(), this.selectedId()!, this.importUrl.trim());
      this.importUrl = '';
      await this.setTracks(result.tracks);
      const values = { added: result.added, skipped: result.skipped, source: result.source };
      return this.i18n.t(
        result.skipped
          ? '{added} morceau(x) importé(s) depuis « {source} » ({skipped} ignoré(s) : indisponibles ou limite de 500).'
          : '{added} morceau(x) importé(s) depuis « {source} ».',
        values,
      );
    });

  protected duration(seconds?: number | null): string {
    if (!seconds) return '';
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = String(seconds % 60).padStart(2, '0');
    return h ? `${h}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`;
  }
}
