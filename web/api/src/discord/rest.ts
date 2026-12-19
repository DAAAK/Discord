import { config } from "../config.js";

const API = "https://discord.com/api/v10";

export class DiscordError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

type Auth = { bot: true } | { bearer: string };

/** Appel à l'API Discord, avec une nouvelle tentative si on est limité (429). */
export async function discord<T>(path: string, auth: Auth, init: RequestInit = {}): Promise<T> {
  const authorization = "bot" in auth ? `Bot ${config.botToken}` : `Bearer ${auth.bearer}`;

  for (let attempt = 0; attempt < 3; attempt++) {
    // Content-Type seulement s'il y a un corps : sinon Discord répond 400 « invalid JSON » (code 50109).
    const headers: Record<string, string> = { Authorization: authorization };
    if (init.body) headers["Content-Type"] = "application/json";

    const response = await fetch(`${API}${path}`, { ...init, headers: { ...headers, ...init.headers } });

    if (response.status === 429) {
      const { retry_after } = (await response.json()) as { retry_after: number };
      await new Promise((resolve) => setTimeout(resolve, retry_after * 1000 + 50));
      continue;
    }

    if (!response.ok) {
      const detail = await response.text().catch(() => "");
      throw new DiscordError(response.status, `Discord ${init.method ?? "GET"} ${path} → ${response.status} ${detail}`);
    }

    return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
  }

  throw new DiscordError(429, `Discord ${path} : trop de requêtes`);
}

const cache = new Map<string, { expires: number; value: Promise<unknown> }>();

/** Mémorise un résultat quelques secondes pour ne pas surcharger l'API Discord. */
export function cached<T>(key: string, seconds: number, load: () => Promise<T>): Promise<T> {
  const hit = cache.get(key);

  if (hit && hit.expires > Date.now()) {
    return hit.value as Promise<T>;
  }

  const value = load();
  cache.set(key, { expires: Date.now() + seconds * 1000, value });
  value.catch(() => cache.delete(key));

  return value;
}

export function forget(prefix: string): void {
  for (const key of cache.keys()) {
    if (key.startsWith(prefix)) cache.delete(key);
  }
}
