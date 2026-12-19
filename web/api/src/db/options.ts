import { defaultOptions } from "../catalog.js";
import { notifyBot } from "./notify.js";
import { pool } from "./pool.js";

async function readOptions(guildId: string, module: string) {
  const { rows } = await pool.query(
    `SELECT Options -> $2 AS value, Options -> 'general' ->> 'language' AS language
     FROM GuildSettings WHERE GuildId = $1`,
    [guildId, module],
  );

  return { saved: (rows[0]?.value ?? {}) as Record<string, unknown>, language: rows[0]?.language ?? "fr" };
}

/** Réglages d'un module : valeurs par défaut (dans la langue du serveur) + celles enregistrées. */
export async function getModuleOptions(guildId: string, module: string): Promise<Record<string, unknown>> {
  const { saved, language } = await readOptions(guildId, module);

  return { ...defaultOptions(module, language), ...saved };
}

/**
 * Enregistre les champs donnés. Une valeur égale à celle par défaut n'est pas gardée :
 * elle suit ainsi la langue du serveur si on la change plus tard.
 */
export async function updateModuleOptions(guildId: string, module: string, values: Record<string, unknown>) {
  const { saved, language } = await readOptions(guildId, module);
  const defaults = defaultOptions(module, language);
  const kept = { ...saved };

  for (const [name, value] of Object.entries(values)) {
    if (JSON.stringify(value) === JSON.stringify(defaults[name])) delete kept[name];
    else kept[name] = value;
  }

  await saveModuleOptions(guildId, module, kept);
  return { ...defaults, ...kept };
}

export async function saveModuleOptions(guildId: string, module: string, value: Record<string, unknown>) {
  await pool.query(
    `INSERT INTO GuildSettings (GuildId, Options) VALUES ($1, jsonb_build_object($2::text, $3::jsonb))
     ON CONFLICT (GuildId) DO UPDATE SET Options = GuildSettings.Options || EXCLUDED.Options`,
    [guildId, module, JSON.stringify(value)],
  );
  await notifyBot(guildId);
}
