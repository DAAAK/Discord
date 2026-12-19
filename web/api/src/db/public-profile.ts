import { pool } from "./pool.js";

/** XP, rang, collection gacha et quiz d'un membre : tout ce qu'affiche sa page publique. */
export async function getPublicProfile(guildId: string, userId: string) {
  const [xp, cards, quiz] = await Promise.all([
    pool.query(
      `SELECT XP AS xp, Level AS level, UserName AS "userName",
              (SELECT COUNT(*)::int + 1 FROM UserXP o WHERE o.GuildId = u.GuildId
                 AND (o.Level, o.XP, -o.UserId) > (u.Level, u.XP, -u.UserId)) AS rank
       FROM UserXP u WHERE GuildId = $1 AND UserId = $2`,
      [guildId, userId],
    ),
    pool.query(
      `SELECT CharacterId AS id, Name AS name, Anime AS anime, Image AS image, Rarity AS rarity,
              PopularityRank AS "popularityRank", Copies AS copies
       FROM GachaCards WHERE GuildId = $1 AND UserId = $2 ORDER BY PopularityRank LIMIT 1000`,
      [guildId, userId],
    ),
    pool.query("SELECT Wins AS wins FROM QuizWins WHERE GuildId = $1 AND UserId = $2", [guildId, userId]),
  ]);

  return {
    xp: xp.rows[0] ?? null,
    cards: cards.rows,
    quizWins: quiz.rows[0]?.wins ?? 0,
  };
}

export interface MemberStats {
  xp: number;
  level: number;
  rank: number | null;
  cards: number;
  quizWins: number;
}

/** Stats de chaque membre du serveur qui a de l'XP, des persos ou des quiz (liste des membres). */
export async function getMemberStats(guildId: string): Promise<Map<string, MemberStats>> {
  const { rows } = await pool.query(
    `WITH ranked AS (
       SELECT UserId, XP, Level, ROW_NUMBER() OVER (ORDER BY Level DESC, XP DESC, UserId)::int AS rank
       FROM UserXP WHERE GuildId = $1
     ),
     cards AS (SELECT UserId, COUNT(*)::int AS cards FROM GachaCards WHERE GuildId = $1 GROUP BY UserId),
     quiz AS (SELECT UserId, Wins FROM QuizWins WHERE GuildId = $1)
     SELECT COALESCE(r.UserId, c.UserId, q.UserId)::text AS "userId",
            COALESCE(r.XP, 0) AS xp, COALESCE(r.Level, 0) AS level, r.rank,
            COALESCE(c.cards, 0) AS cards, COALESCE(q.Wins, 0) AS "quizWins"
     FROM ranked r
     FULL JOIN cards c ON c.UserId = r.UserId
     FULL JOIN quiz q ON q.UserId = COALESCE(r.UserId, c.UserId)`,
    [guildId],
  );

  return new Map(rows.map(({ userId, ...stats }) => [userId as string, stats as MemberStats]));
}
