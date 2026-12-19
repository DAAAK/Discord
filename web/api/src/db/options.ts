import { catalog } from "../catalog.js";
import { notifyBot } from "./notify.js";
import { pool } from "./pool.js";

/** Réglages d'un module : valeurs par défaut du catalogue + celles enregistrées. */
export async function getModuleOptions(guildId: string, module: string): Promise<Record<string, unknown>> {
  const { rows } = await pool.query("SELECT Options -> $2 AS value FROM GuildSettings WHERE GuildId = $1", [
    guildId,
    module,
  ]);

  return { ...catalog.options[module], ...(rows[0]?.value ?? {}) };
}

export async function saveModuleOptions(guildId: string, module: string, value: Record<string, unknown>) {
  await pool.query(
    `INSERT INTO GuildSettings (GuildId, Options) VALUES ($1, jsonb_build_object($2::text, $3::jsonb))
     ON CONFLICT (GuildId) DO UPDATE SET Options = GuildSettings.Options || EXCLUDED.Options`,
    [guildId, module, JSON.stringify(value)],
  );
  await notifyBot(guildId);
}
