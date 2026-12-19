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
