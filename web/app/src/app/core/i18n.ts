import { Injectable, Pipe, PipeTransform, computed, inject, signal } from '@angular/core';

import { EN } from './i18n.en';

export type SiteLanguage = 'fr' | 'en';

const STORAGE_KEY = 'siteLanguage';

/** Langue enregistrée sur ce navigateur, sinon celle du navigateur (français par défaut). */
function initialLanguage(): SiteLanguage {
  const saved = typeof localStorage !== 'undefined' ? localStorage.getItem(STORAGE_KEY) : null;
  if (saved === 'fr' || saved === 'en') return saved;
  return typeof navigator !== 'undefined' && !navigator.language.toLowerCase().startsWith('fr') ? 'en' : 'fr';
}

/**
 * Langue du site (indépendante de celle du bot sur chaque serveur).
 * Les textes sont écrits en français dans le code ; `EN` donne leur traduction anglaise.
 */
@Injectable({ providedIn: 'root' })
export class I18n {
  readonly language = signal<SiteLanguage>(initialLanguage());
  /** Pour les dates et les heures */
  readonly locale = computed(() => (this.language() === 'en' ? 'en-GB' : 'fr-FR'));

  constructor() {
    document.documentElement.lang = this.language();
  }

  setLanguage(language: SiteLanguage): void {
    this.language.set(language);
    localStorage.setItem(STORAGE_KEY, language);
    document.documentElement.lang = language;
  }

  /** t('Bonjour {name}', { name: 'Alice' }) : traduit puis remplit les {valeurs}. */
  t(text: string, values: Record<string, string | number> = {}): string {
    let result = this.language() === 'en' ? (EN[text] ?? text) : text;
    for (const [key, value] of Object.entries(values)) result = result.replaceAll(`{${key}}`, String(value));
    return result;
  }
}

/** {{ 'Enregistrer' | t }} — se met à jour quand on change de langue. */
@Pipe({ name: 't', pure: false })
export class TranslatePipe implements PipeTransform {
  private readonly i18n = inject(I18n);

  transform(text: string | null | undefined, values?: Record<string, string | number>): string {
    return text ? this.i18n.t(text, values) : '';
  }
}
