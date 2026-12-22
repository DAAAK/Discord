import type { PoolClient } from "pg";

import { pool } from "./pool.js";

// Doit correspondre à NOTIFY_CHANNEL dans bot/services/guild_settings/listener.py
const NOTIFY_CHANNEL = "guild_settings_changed";

/** Prévient le bot : il vide son cache pour ce serveur et republie ses messages (aide, webtoons). */
export async function notifyBot(guildId: string, client: PoolClient | typeof pool = pool): Promise<void> {
  await client.query("SELECT pg_notify($1, $2)", [NOTIFY_CHANNEL, guildId]);
}
