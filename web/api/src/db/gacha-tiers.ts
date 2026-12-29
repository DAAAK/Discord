import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { pool } from "./pool.js";

/** Paliers de collection par anime (shared/gacha.json « tiers »), comme le bot (cogs/gacha/tiers.py). */
export interface Tier {
  key: string;
  emoji: string;
  label: string;
  labelEn: string;
  title: string;
  titleEn: string;
}

export const TIER_LIST: Tier[] = JSON.parse(
  readFileSync(fileURLToPath(new URL("../../../../shared/gacha.json", import.meta.url)), "utf-8"),
).tiers;

/** bronze, Count → tierBronzeCount */
export function tierKey(tier: Tier, bonus: string): string {
  return `tier${tier.key[0].toUpperCase()}${tier.key.slice(1)}${bonus}`;
}

/** Le plus haut palier atteint avec `count` persos (null : aucun). Un seuil à 0 désactive le palier. */
export function tierFor(count: number, options: Record<string, unknown>): Tier | null {
  let reached: Tier | null = null;
  for (const tier of TIER_LIST) {
    const needed = Number(options[tierKey(tier, "Count")] ?? 0);
    if (needed > 0 && needed <= count) reached = tier;
  }
  return reached;
}

/** Persos qu'il faut au n°1 d'un anime pour la couronne 👑 : le premier palier. */
export function crownMinimum(options: Record<string, unknown>): number {
  return Math.max(1, Number(options[tierKey(TIER_LIST[0], "Count")] ?? 1));
}

export interface AnimeLeader {
  anime: string;
  userId: string;
  userName: string | null;
  count: number;
  tier: string | null;
}

/** Le n°1 de chaque anime du serveur (à égalité : le premier arrivé), à partir de `minimum` persos. */
export async function getAnimeLeaders(guildId: string, options: Record<string, unknown>): Promise<AnimeLeader[]> {
  const { rows } = await pool.query(
    `SELECT l.anime, l."userId", x.UserName AS "userName", l.count FROM (
       SELECT DISTINCT ON (Anime) Anime AS anime, UserId AS uid, UserId::text AS "userId", count FROM (
         SELECT Anime, UserId, COUNT(*)::int AS count, MIN(FirstAt) AS first FROM GachaCards
         WHERE GuildId = $1 AND Anime IS NOT NULL GROUP BY Anime, UserId) c
       WHERE count >= $2 ORDER BY Anime, count DESC, first, UserId) l
     LEFT JOIN UserXP x ON x.GuildId = $1 AND x.UserId = l.uid
     ORDER BY l.count DESC, l.anime`,
    [guildId, crownMinimum(options)],
  );
  return rows.map((row) => ({ ...row, tier: tierFor(row.count, options)?.key ?? null }));
}
