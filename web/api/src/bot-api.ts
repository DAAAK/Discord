import { config } from "./config.js";

/** Le bot ne répond pas (arrêté, en redémarrage) ou BOT_API_URL n'est pas configurée. */
export class BotUnavailable extends Error {}

/**
 * Appel à la mini-API interne du bot (bot/bot_api) : statut, aperçus des cartes, musiques.
 * Sur Railway : BOT_API_URL = http://<service du bot>.railway.internal:8080, même BOT_API_TOKEN des deux côtés.
 */
export async function botApi(
  path: string,
  query: Record<string, string | undefined> = {},
  timeoutMs = 15_000,
  /** POST avec ce corps JSON, ou ces octets (vidéo) ; sinon GET */
  body?: unknown,
): Promise<Response> {
  if (!config.botApiUrl || !config.botApiToken) {
    throw new BotUnavailable("API du bot non configurée (BOT_API_URL / BOT_API_TOKEN)");
  }

  let url: URL;
  try {
    url = new URL(`${config.botApiUrl}${path}`);
  } catch {
    // Ex. « http://:8080 » : la référence ${{service.RAILWAY_PRIVATE_DOMAIN}} ne correspond à aucun service
    throw new BotUnavailable(`BOT_API_URL invalide (« ${config.botApiUrl} ») : vérifie le nom du service du bot`);
  }

  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined) url.searchParams.set(key, value);
  }

  const binary = body instanceof Uint8Array;
  try {
    return await fetch(url, {
      method: body === undefined ? "GET" : "POST",
      headers: {
        Authorization: `Bearer ${config.botApiToken}`,
        ...(body === undefined ? {} : { "Content-Type": binary ? "application/octet-stream" : "application/json" }),
      },
      body: body === undefined ? undefined : binary ? (body as Uint8Array<ArrayBuffer>) : JSON.stringify(body),
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch (error) {
    console.error(`⚠️ API du bot injoignable (${url.host}) :`, (error as Error).cause ?? error);
    throw new BotUnavailable(`Le bot ne répond pas à ${url.host}`);
  }
}

/** Réponse JSON du bot ; ses erreurs (400, 404) gardent leur code et leur message. */
export async function botJson<T>(path: string, query: Record<string, string | undefined> = {}, timeoutMs?: number) {
  const response = await botApi(path, query, timeoutMs);
  const body = (await response.json().catch(() => ({}))) as T & { error?: string };

  return { status: response.status, body };
}

/** POST au bot (ex. remise à zéro) : réponse JSON, ses erreurs (400, 404) gardent leur code et leur message. */
export async function botPost<T>(path: string, body: unknown, timeoutMs = 60_000) {
  const response = await botApi(path, {}, timeoutMs, body);
  return { status: response.status, body: (await response.json().catch(() => ({}))) as T & { error?: string } };
}

/** Envoie des octets (vidéo) au bot : réponse JSON, ses erreurs gardent leur code et leur message. */
export async function botUpload<T>(path: string, query: Record<string, string>, data: Uint8Array, timeoutMs = 60_000) {
  const response = await botApi(path, query, timeoutMs, data);
  return { status: response.status, body: (await response.json().catch(() => ({}))) as T & { error?: string } };
}
