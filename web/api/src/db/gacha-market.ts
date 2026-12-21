import { pool } from "./pool.js";

/** Ventes du marché gacha (créées par /vendre ou le site). Une vente dont le perso a changé de main est ignorée. */
export async function getMarket(guildId: string) {
  const { rows } = await pool.query(
    `SELECT m.CharacterId::int AS "characterId", m.SellerId::text AS "sellerId", m.Price::float8 AS price,
            m.ListedAt AS "listedAt", c.Name AS name, c.Anime AS anime, c.Image AS image, c.Rarity AS rarity
     FROM GachaMarket m
     JOIN GachaCards c ON c.GuildId = m.GuildId AND c.UserId = m.SellerId AND c.CharacterId = m.CharacterId
     WHERE m.GuildId = $1
     ORDER BY m.ListedAt DESC
     LIMIT 500`,
    [guildId],
  );
  return rows;
}

/** Mes persos pas encore en vente (formulaire « Vendre un perso »). */
export async function getSellableCards(guildId: string, userId: string) {
  const { rows } = await pool.query(
    `SELECT c.CharacterId::int AS "characterId", c.Name AS name, c.Anime AS anime, c.Rarity AS rarity
     FROM GachaCards c
     WHERE c.GuildId = $1 AND c.UserId = $2
       AND NOT EXISTS (SELECT 1 FROM GachaMarket m
                       WHERE m.GuildId = c.GuildId AND m.CharacterId = c.CharacterId AND m.SellerId = c.UserId)
     ORDER BY c.PopularityRank
     LIMIT 1000`,
    [guildId, userId],
  );
  return rows;
}
