import { notifyBot } from "./notify.js";
import { pool } from "./pool.js";

export interface GuildSettings {
  modules: string[];
  /** module -> ID du salon. En texte : les IDs Discord dépassent la précision des nombres JS. */
  channels: Record<string, string>;
}

/** null si le serveur n'a jamais été configuré (/setup ou site). */
export async function getGuildSettings(guildId: string): Promise<GuildSettings | null> {
  const { rows } = await pool.query(
    `SELECT Modules AS modules,
            (SELECT COALESCE(jsonb_object_agg(key, value::text), '{}')
             FROM jsonb_each(Channels)) AS channels
     FROM GuildSettings
     WHERE GuildId = $1 AND ConfiguredAt IS NOT NULL`,
    [guildId],
  );

  return rows[0] ?? null;
}

export async function saveGuildSettings(guildId: string, settings: GuildSettings): Promise<void> {
  const keys = Object.keys(settings.channels);
  const values = keys.map((key) => settings.channels[key]);
  const client = await pool.connect();

  try {
    await client.query("BEGIN");

    // Les salons sont stockés en nombres JSON (comme le fait le bot Python), sans perte de précision.
    await client.query(
      `INSERT INTO GuildSettings (GuildId, Modules, Channels, ConfiguredAt)
       VALUES ($1, $2,
         (SELECT COALESCE(jsonb_object_agg(k, v::numeric), '{}') FROM unnest($3::text[], $4::text[]) AS t(k, v)),
         NOW())
       ON CONFLICT (GuildId) DO UPDATE
       SET Modules = EXCLUDED.Modules, Channels = EXCLUDED.Channels, ConfiguredAt = NOW()`,
      [guildId, settings.modules, keys, values],
    );

    // Prévient le bot : il vide son cache et republie ses messages permanents.
    await notifyBot(guildId, client);
    await client.query("COMMIT");
  } catch (error) {
    await client.query("ROLLBACK");
    throw error;
  } finally {
    client.release();
  }
}
