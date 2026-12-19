import { pool } from "./pool.js";

/** Fuseau horaire connu de PostgreSQL (ex. Europe/Paris), sinon UTC. */
async function knownTimeZone(timeZone: string): Promise<string> {
  const { rowCount } = await pool.query("SELECT 1 FROM pg_timezone_names WHERE name = $1", [timeZone]);
  return rowCount ? timeZone : "UTC";
}

/**
 * Activité du serveur sur `days` jours, dans le fuseau du navigateur :
 * jour par jour (messages, minutes en vocal, arrivées, départs) et heure par heure (heures de pointe).
 */
export async function getServerStats(guildId: string, days: number, timeZone: string) {
  const zone = await knownTimeZone(timeZone);
  const [daily, hourly] = await Promise.all([
    pool.query(
      `SELECT to_char(d.day, 'YYYY-MM-DD') AS day,
              COALESCE(SUM(a.Messages), 0)::int AS messages, COALESCE(SUM(a.VoiceMinutes), 0)::int AS "voiceMinutes",
              COALESCE(SUM(a.Joins), 0)::int AS joins, COALESCE(SUM(a.Leaves), 0)::int AS leaves
       FROM generate_series((NOW() AT TIME ZONE $3)::date - ($2::int - 1), (NOW() AT TIME ZONE $3)::date, '1 day') AS d(day)
       LEFT JOIN ServerActivity a ON a.GuildId = $1 AND (a.Bucket AT TIME ZONE $3)::date = d.day
       GROUP BY d.day ORDER BY d.day`,
      [guildId, days, zone],
    ),
    pool.query(
      `SELECT h.hour, COALESCE(SUM(a.Messages), 0)::int AS messages, COALESCE(SUM(a.VoiceMinutes), 0)::int AS "voiceMinutes"
       FROM generate_series(0, 23) AS h(hour)
       LEFT JOIN ServerActivity a ON a.GuildId = $1 AND a.Bucket >= NOW() - make_interval(days => $2)
            AND EXTRACT(HOUR FROM a.Bucket AT TIME ZONE $3)::int = h.hour
       GROUP BY h.hour ORDER BY h.hour`,
      [guildId, days, zone],
    ),
  ]);

  return { timeZone: zone, days: daily.rows, hours: hourly.rows };
}
