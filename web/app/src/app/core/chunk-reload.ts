import { NavigationError } from '@angular/router';

const KEY = 'chunk-reload-at';
const MIN_GAP_MS = 10_000;

/**
 * Après un déploiement, un onglet resté ouvert demande des fichiers de l'ancienne version
 * (chunk-XXXX.js) qui n'existent plus : la page ne s'ouvre pas. On recharge alors le site une
 * fois, vers la page demandée, pour prendre la nouvelle version. Pas deux fois en 10 s (pas de boucle).
 */
export function reloadOnMissingChunk(event: NavigationError): void {
  const message = String((event.error as Error | undefined)?.message ?? event.error);

  if (!/dynamically imported module|Importing a module script failed|ChunkLoadError/i.test(message)) return;

  const last = Number(sessionStorage.getItem(KEY) ?? 0);
  if (Date.now() - last < MIN_GAP_MS) return;

  sessionStorage.setItem(KEY, String(Date.now()));
  window.location.assign(event.url);
}
