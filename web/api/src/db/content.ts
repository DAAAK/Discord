import { notifyBot } from "./notify.js";
import { pool } from "./pool.js";

type Values = Record<string, string | number>;

export interface ContentKind {
  table: string;
  /** Colonne qui identifie une ligne dans un serveur (et son nom JSON) */
  key: { column: string; name: string; bigint?: boolean };
  fields: { column: string; name: string }[];
  insertDefaults?: Record<string, number>;
  /** Le bot doit republier un message permanent (menu d'aide, liste des webtoons) */
  refreshBot?: boolean;
  validate: (body: Record<string, unknown>, partial: boolean) => Values | string;
}

const select = (kind: ContentKind) =>
  [
    `${kind.key.column}${kind.key.bigint ? "::text" : ""} AS "${kind.key.name}"`,
    ...kind.fields.map((f) => `${f.column} AS "${f.name}"`),
  ].join(", ");

export async function listContent(kind: ContentKind, guildId: string) {
  const { rows } = await pool.query(
    `SELECT ${select(kind)} FROM ${kind.table} WHERE GuildId = $1 ORDER BY ${kind.key.column}`,
    [guildId],
  );

  return rows;
}

export async function createContent(kind: ContentKind, guildId: string, values: Values): Promise<boolean> {
  const defaults = kind.insertDefaults ?? {};
  const columns = [kind.key.column, ...kind.fields.map((f) => f.column), ...Object.keys(defaults)];
  const params = [values[kind.key.name], ...kind.fields.map((f) => values[f.name]), ...Object.values(defaults)];
  const placeholders = params.map((_, i) => `$${i + 2}`).join(", ");

  const { rowCount } = await pool.query(
    `INSERT INTO ${kind.table} (GuildId, ${columns.join(", ")}) VALUES ($1, ${placeholders}) ON CONFLICT DO NOTHING`,
    [guildId, ...params],
  );

  if (rowCount && kind.refreshBot) await notifyBot(guildId);
  return rowCount === 1;
}

export async function updateContent(kind: ContentKind, guildId: string, key: string, values: Values) {
  const fields = kind.fields.filter((f) => f.name in values);
  if (!fields.length) return false;

  const { rowCount } = await pool.query(
    `UPDATE ${kind.table} SET ${fields.map((f, i) => `${f.column} = $${i + 3}`).join(", ")}
     WHERE GuildId = $1 AND ${kind.key.column} = $2`,
    [guildId, key, ...fields.map((f) => values[f.name])],
  );

  if (rowCount && kind.refreshBot) await notifyBot(guildId);
  return rowCount === 1;
}

export async function deleteContent(kind: ContentKind, guildId: string, key: string) {
  const { rowCount } = await pool.query(
    `DELETE FROM ${kind.table} WHERE GuildId = $1 AND ${kind.key.column} = $2`,
    [guildId, key],
  );

  if (rowCount && kind.refreshBot) await notifyBot(guildId);
  return rowCount === 1;
}
