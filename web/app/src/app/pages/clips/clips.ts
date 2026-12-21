import { Component, ElementRef, computed, effect, inject, input, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { ApiService, errorMessage } from '../../core/api.service';
import { TranslatePipe } from '../../core/i18n';
import { ClipInfo, ClipSource } from '../../core/models';

/** 62.4 → « 1:02.4 » */
function clock(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const rest = (seconds - minutes * 60).toFixed(1).padStart(4, '0');
  return `${minutes}:${rest}`;
}

/**
 * « Clips » (espace membre) : colle un lien Medal, choisis le passage dans le lecteur, le bot le coupe
 * et le poste dans le salon des clips du serveur. Mêmes règles que la commande /clip.
 * Sert aussi dans l'onglet 🎬 Clips d'un serveur (embedded, guild et refresh donnés par l'onglet).
 */
@Component({
  selector: 'app-clips-page',
  imports: [FormsModule, RouterLink, TranslatePipe],
  templateUrl: './clips.html',
  styleUrl: './clips.scss',
})
export class ClipsPage {
  private readonly api = inject(ApiService);
  private readonly video = viewChild<ElementRef<HTMLVideoElement>>('player');
  private readonly routeGuild = inject(ActivatedRoute).snapshot.paramMap.get('guildId') ?? '';

  /** Dans l'onglet du serveur : l'id du serveur, sans le lien retour ni le grand titre. */
  readonly guild = input<string>();
  readonly embedded = input(false);
  /** L'onglet l'augmente quand les réglages changent, pour relire salon et limites. */
  readonly refresh = input(0);
  protected readonly guildId = computed(() => this.guild() || this.routeGuild);
  protected readonly clock = clock;

  protected readonly info = signal<ClipInfo | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly link = signal('');
  protected readonly loading = signal(false);
  protected readonly clip = signal<ClipSource | null>(null);
  protected readonly start = signal(0);
  protected readonly end = signal(0);
  protected readonly title = signal('');
  protected readonly posting = signal(false);
  protected readonly posted = signal<{ url: string; channel: string } | null>(null);
  private previewUntil: number | null = null;

  protected readonly length = computed(() => Math.max(0, this.end() - this.start()));
  /** Ce qui empêche de publier, ou null si tout est bon. */
  protected readonly problem = computed(() => {
    const info = this.info();
    if (!info?.enabled) return 'Le module Clips n\'est pas activé sur ce serveur.';
    if (!info.channel) return 'Aucun salon des clips n\'est choisi : un admin doit le régler sur le site.';
    if (this.length() < 1) return 'La fin doit être au moins 1 seconde après le début.';
    if (info.maxSeconds && this.length() > info.maxSeconds) return 'Passage trop long.';
    return null;
  });

  constructor() {
    effect(() => {
      const id = this.guildId();
      this.refresh();
      if (!id) return;
      this.api.clipInfo(id).then(
        (info) => this.info.set(info),
        (error) => this.error.set(errorMessage(error)),
      );
    });
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    this.posted.set(null);
    try {
      const clip = await this.api.resolveClip(this.guildId(), this.link().trim());
      const max = this.info()?.maxSeconds || clip.duration;
      this.clip.set(clip);
      this.title.set(clip.title);
      this.start.set(0);
      this.end.set(Math.min(clip.duration, max));
    } catch (error) {
      this.clip.set(null);
      this.error.set(errorMessage(error));
    } finally {
      this.loading.set(false);
    }
  }

  /** Les curseurs : le début ne dépasse pas la fin, et la vidéo montre l'image choisie. */
  setStart(value: number): void {
    this.start.set(Math.min(value, this.end() - 1));
    this.seek(this.start());
  }

  setEnd(value: number): void {
    this.end.set(Math.max(value, this.start() + 1));
    this.seek(this.end());
  }

  /** « Début ici » / « Fin ici » : la position de lecture actuelle. */
  markStart(): void {
    this.setStart(this.position());
  }

  markEnd(): void {
    this.setEnd(this.position());
  }

  /** Regarder seulement le passage choisi. */
  preview(): void {
    const player = this.video()?.nativeElement;
    if (!player) return;
    this.previewUntil = this.end();
    player.currentTime = this.start();
    void player.play();
  }

  onTime(): void {
    const player = this.video()?.nativeElement;
    if (player && this.previewUntil !== null && player.currentTime >= this.previewUntil) {
      player.pause();
      this.previewUntil = null;
    }
  }

  async publish(): Promise<void> {
    const clip = this.clip();
    if (!clip || this.problem()) return;
    this.posting.set(true);
    this.error.set(null);
    try {
      const title = this.title().trim().slice(0, 100) || null;
      this.posted.set(await this.api.postClip(this.guildId(), { url: this.link().trim(), start: this.start(), end: this.end(), title }));
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.posting.set(false);
    }
  }

  private position(): number {
    return Math.round((this.video()?.nativeElement.currentTime ?? 0) * 10) / 10;
  }

  private seek(seconds: number): void {
    const player = this.video()?.nativeElement;
    if (player) {
      this.previewUntil = null;
      player.pause();
      player.currentTime = seconds;
    }
  }
}
