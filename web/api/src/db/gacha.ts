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

/** Classement « valeur de collection » : somme des points de rareté (shared/gacha.json) de chaque membre. */
export async function getGachaValueRanking(guildId: string, points: Record<string, number>, limit = 10) {
  const { rows } = await pool.query(
    `SELECT c.UserId::text AS "userId", MAX(x.UserName) AS "userName",
            SUM(COALESCE(($2::jsonb ->> c.Rarity)::int, 1))::int AS value, COUNT(*)::int AS cards
     FROM GachaCards c
     LEFT JOIN UserXP x ON x.GuildId = c.GuildId AND x.UserId = c.UserId
     WHERE c.GuildId = $1
     GROUP BY c.UserId
     ORDER BY value DESC, cards DESC, c.UserId
     LIMIT $3`,
    [guildId, JSON.stringify(points), limit],
  );
  return rows;
}

/** Classement des trios légendaires réunis (chacun compte une fois, même échangé depuis). */
export async function getGachaTrioRanking(guildId: string, limit = 10) {
  const { rows } = await pool.query(
    `SELECT t.UserId::text AS "userId", MAX(x.UserName) AS "userName",
            COUNT(*)::int AS trios, ARRAY_AGG(t.Anime ORDER BY t.At) AS animes
     FROM GachaTrios t
     LEFT JOIN UserXP x ON x.GuildId = t.GuildId AND x.UserId = t.UserId
     WHERE t.GuildId = $1
     GROUP BY t.UserId
     ORDER BY trios DESC, MIN(t.At), t.UserId
     LIMIT $2`,
    [guildId, limit],
  );
  return rows;
}
