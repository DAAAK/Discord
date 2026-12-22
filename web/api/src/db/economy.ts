import { pool } from "./pool.js";

/** Article de la boutique (créé ici, acheté avec /shop sur Discord). */
export const ITEM_KINDS = [
  "xp_boost", "xp_pack", "gacha", "streak_shield", "color", "crime",
  "mystery_box", "gacha_pack", "coin_boost", "daily_double", "badge", "golden_poster", "wheel_spin", "double_win",
] as const;
export type ItemKind = (typeof ITEM_KINDS)[number];

export interface ShopItem {
  id: number;
  kind: ItemKind;
  name: string;
  description: string;
  price: number;
  roleId: string | null;
  durationHours: number | null;
  /** xp_boost : multiplicateur en % (200 = ×2) ; xp_pack : XP donnée ; wheel_spin, double_win : nombre */
  amount: number | null;
  /** gacha : rareté minimum */
  rarity: string | null;
  /** badge : l'emoji affiché */
  emoji: string | null;
  stock: number | null;
  enabled: boolean;
}

const ITEM = `Id AS id, Kind AS kind, Amount AS amount, Rarity AS rarity, Emoji AS emoji, Name AS name, Description AS description, Price AS price, RoleId::text AS "roleId",
  DurationHours AS "durationHours", Stock AS stock, Enabled AS enabled`;

export const MAX_ITEMS = 25; // un menu Discord affiche 25 choix au plus

export async function getShopItems(guildId: string): Promise<ShopItem[]> {
  const { rows } = await pool.query(`SELECT ${ITEM} FROM ShopItems WHERE GuildId = $1 ORDER BY Price, Id`, [guildId]);
  return rows;
}

export async function countShopItems(guildId: string): Promise<number> {
  const { rows } = await pool.query("SELECT COUNT(*)::int AS count FROM ShopItems WHERE GuildId = $1", [guildId]);
  return rows[0].count;
}

type ItemFields = Omit<ShopItem, "id">;

export async function createShopItem(guildId: string, item: ItemFields): Promise<ShopItem> {
  const { rows } = await pool.query(
    `INSERT INTO ShopItems (GuildId, Name, Description, Price, RoleId, DurationHours, Stock, Enabled, Kind, Amount, Rarity,
                            Emoji)
     VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12) RETURNING ${ITEM}`,
    [guildId, item.name, item.description, item.price, item.roleId, item.durationHours, item.stock, item.enabled,
     item.kind, item.amount, item.rarity, item.emoji],
  );
  return rows[0];
}

export async function updateShopItem(guildId: string, id: number, item: ItemFields): Promise<ShopItem | null> {
  const { rows } = await pool.query(
    `UPDATE ShopItems SET Name = $3, Description = $4, Price = $5, RoleId = $6, DurationHours = $7, Stock = $8,
            Enabled = $9, Kind = $10, Amount = $11, Rarity = $12, Emoji = $13
     WHERE GuildId = $1 AND Id = $2 RETURNING ${ITEM}`,
    [guildId, id, item.name, item.description, item.price, item.roleId, item.durationHours, item.stock, item.enabled,
     item.kind, item.amount, item.rarity, item.emoji],
  );
  return rows[0] ?? null;
}

export async function deleteShopItem(guildId: string, id: number): Promise<boolean> {
  const { rowCount } = await pool.query("DELETE FROM ShopItems WHERE GuildId = $1 AND Id = $2", [guildId, id]);
  return (rowCount ?? 0) > 0;
}

/** Les plus riches, les pièces en circulation et les derniers achats. */
export async function getEconomyOverview(guildId: string) {
  const [richest, totals, purchases] = await Promise.all([
    pool.query(
      `SELECT w.UserId::text AS "userId", x.UserName AS "userName", w.Balance::float8 AS balance
       FROM Wallets w LEFT JOIN UserXP x ON x.GuildId = w.GuildId AND x.UserId = w.UserId
       WHERE w.GuildId = $1 AND w.Balance > 0 ORDER BY w.Balance DESC, w.UserId LIMIT 10`,
      [guildId],
    ),
    pool.query(
      `SELECT COALESCE(SUM(Balance), 0)::float8 AS coins, COUNT(*) FILTER (WHERE Balance > 0)::int AS holders
       FROM Wallets WHERE GuildId = $1`,
      [guildId],
    ),
    pool.query(
      `SELECT p.UserId::text AS "userId", x.UserName AS "userName", p.ItemName AS item, p.Price AS price,
              p.CreatedAt AS "createdAt", p.ExpiresAt AS "expiresAt", p.Ended AS ended
       FROM ShopPurchases p LEFT JOIN UserXP x ON x.GuildId = p.GuildId AND x.UserId = p.UserId
       WHERE p.GuildId = $1 ORDER BY p.CreatedAt DESC LIMIT 20`,
      [guildId],
    ),
  ]);

  return {
    richest: richest.rows,
    coins: totals.rows[0].coins as number,
    holders: totals.rows[0].holders,
    purchases: purchases.rows,
  };
}

/** Fixe le solde d'un membre (onglet Économie, admins) ; retourne l'ancien et le nouveau solde. */
export async function setBalance(guildId: string, userId: string, balance: number) {
  const { rows } = await pool.query(
    `WITH old AS (SELECT Balance FROM Wallets WHERE GuildId = $1 AND UserId = $2)
     INSERT INTO Wallets (GuildId, UserId, Balance) VALUES ($1, $2, $3)
     ON CONFLICT (GuildId, UserId) DO UPDATE SET Balance = EXCLUDED.Balance
     RETURNING COALESCE((SELECT Balance FROM old), 0)::float8 AS before, Balance::float8 AS balance`,
    [guildId, userId, balance],
  );
  return rows[0] as { before: number; balance: number };
}

/** Solde et place au classement des plus riches (page publique). */
export async function getWallet(guildId: string, userId: string) {
  const { rows } = await pool.query(
    `SELECT Balance::float8 AS balance,
            (SELECT COUNT(*)::int + 1 FROM Wallets o WHERE o.GuildId = w.GuildId
               AND (o.Balance, -o.UserId) > (w.Balance, -w.UserId)) AS rank
     FROM Wallets w WHERE GuildId = $1 AND UserId = $2`,
    [guildId, userId],
  );
  const wallet = rows[0];
  return wallet && wallet.balance > 0 ? wallet : { balance: 0, rank: null };
}

/** Solde de chaque membre qui a des pièces (liste des membres). */
export async function getBalances(guildId: string): Promise<Map<string, number>> {
  const { rows } = await pool.query(
    "SELECT UserId::text AS id, Balance::float8 AS balance FROM Wallets WHERE GuildId = $1 AND Balance > 0",
    [guildId],
  );
  return new Map(rows.map((row) => [row.id as string, row.balance as number]));
}

/** Monnaie du serveur, ou null si le module Économie est désactivé (modules null : jamais configuré, tout est actif). */
export function economyCurrency(modules: string[] | null, options: Record<string, unknown>) {
  if (modules && !modules.includes("economy")) return null;
  return { name: String(options.currencyName), emoji: String(options.currencyEmoji) };
}

/** Badges achetés par un membre (page publique), du plus ancien au plus récent. */
export async function getBadges(guildId: string, userId: string): Promise<{ emoji: string; name: string }[]> {
  const { rows } = await pool.query(
    "SELECT Emoji AS emoji, Name AS name FROM MemberBadges WHERE GuildId = $1 AND UserId = $2 ORDER BY CreatedAt",
    [guildId, userId],
  );
  return rows;
}
