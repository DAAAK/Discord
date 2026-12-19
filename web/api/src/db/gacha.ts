import { pool } from "./pool.js";

/** Meilleurs collectionneurs du gacha : nombre de persos différents, tirages, meilleur perso. */
export async function getGachaCollectors(guildId: string, limit = 10) {
  const { rows } = await pool.query(
    `SELECT c.UserId::text AS "userId", MAX(x.UserName) AS "userName",
            COUNT(*)::int AS "unique", SUM(c.Copies)::int AS rolls,
            (ARRAY_AGG(c.Name ORDER BY c.PopularityRank))[1] AS "bestName",
            (ARRAY_AGG(c.Rarity ORDER BY c.PopularityRank))[1] AS "bestRarity"
     FROM GachaCards c
     LEFT JOIN UserXP x ON x.GuildId = c.GuildId AND x.UserId = c.UserId
     WHERE c.GuildId = $1
     GROUP BY c.UserId
     ORDER BY "unique" DESC, rolls DESC, c.UserId
     LIMIT $2`,
    [guildId, limit],
  );

  return rows;
}
