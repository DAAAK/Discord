import { pool } from "./pool.js";

/** Même formule que le bot (bot/database/repositories/xp/writes.py). */
export const levelForXp = (xp: number) => Math.floor(Math.sqrt(xp / 10));

export async function getLeaderboard(guildId: string, search: string, offset: number, limit = 25) {
  const { rows } = await pool.query(
    `SELECT UserId::text AS "userId", UserName AS "userName", XP AS xp, Level AS level,
            COUNT(*) OVER () AS total
     FROM UserXP WHERE GuildId = $1 AND UserName ILIKE '%' || $2 || '%'
     ORDER BY Level DESC, XP DESC, UserId LIMIT $3 OFFSET $4`,
    [guildId, search, limit, offset],
  );

  return { total: Number(rows[0]?.total ?? 0), members: rows.map(({ total, ...row }) => row) };
}

export async function setMemberXp(guildId: string, userId: string, xp: number) {
  const { rowCount } = await pool.query(
    "UPDATE UserXP SET XP = $3, Level = $4 WHERE GuildId = $1 AND UserId = $2",
    [guildId, userId, xp, levelForXp(xp)],
  );

  return rowCount === 1;
}

export async function getLevelRoles(guildId: string) {
  const { rows } = await pool.query(
    `SELECT Level AS level, RoleId::text AS "roleId" FROM LevelRoles WHERE GuildId = $1 ORDER BY Level`,
    [guildId],
  );

  return rows as { level: number; roleId: string }[];
}

export async function setLevelRole(guildId: string, level: number, roleId: string) {
  await pool.query(
    `INSERT INTO LevelRoles (GuildId, Level, RoleId) VALUES ($1, $2, $3)
     ON CONFLICT (GuildId, Level) DO UPDATE SET RoleId = EXCLUDED.RoleId`,
    [guildId, level, roleId],
  );
}

export async function deleteLevelRole(guildId: string, level: number) {
  const { rowCount } = await pool.query("DELETE FROM LevelRoles WHERE GuildId = $1 AND Level = $2", [guildId, level]);

  return rowCount === 1;
}
