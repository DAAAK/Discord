import { getAnimeLeaders, tierFor } from "./gacha-tiers.js";
import { getModuleOptions } from "./options.js";
import { pool } from "./pool.js";

interface TrioCharacter {
  id: number;
  name: string;
  image: string | null;
}

/** Un perso du trio légendaire : à ce membre, à un autre (son nom), ou libre (owner null). */
export interface TrioSlot extends TrioCharacter {
  mine: boolean;
  owner: string | null;
}

export interface PublicAnime {
  anime: string;
  count: number;
  cover: string | null;
  trioDone: boolean;
  trio: TrioSlot[];
  /** Palier de collection atteint sur cet anime (bronze, silver…), null : aucun */
  tier: string | null;
  /** n°1 du serveur sur cet anime (couronne 👑) */
  crown: boolean;
}

/**
 * Collection d'un membre par anime (page publique) : affiche et trio légendaire viennent du cache
 * AniList du bot (GachaAnimes, vide tant que le bot ne l'a pas rempli), avec qui possède chaque perso du trio.
 */
export async function getPublicAnimes(guildId: string, userId: string): Promise<PublicAnime[]> {
  const { rows } = await pool.query(
    `SELECT c.Anime AS anime, COUNT(*)::int AS count, a.Cover AS cover, COALESCE(a.Trio, '[]'::jsonb) AS trio,
            EXISTS (SELECT 1 FROM GachaTrios t WHERE t.GuildId = $1 AND t.UserId = $2 AND t.Anime = c.Anime) AS "trioDone"
     FROM GachaCards c LEFT JOIN GachaAnimes a ON a.Anime = c.Anime
     WHERE c.GuildId = $1 AND c.UserId = $2 AND c.Anime IS NOT NULL
     GROUP BY c.Anime, a.Cover, a.Trio
     ORDER BY count DESC, c.Anime`,
    [guildId, userId],
  );

  const options = await getModuleOptions(guildId, "gacha");
  const crowned = new Set(
    (await getAnimeLeaders(guildId, options)).filter((leader) => leader.userId === userId).map((leader) => leader.anime),
  );
  const ids = rows.flatMap((row) => (row.trio as TrioCharacter[]).map((character) => character.id));
  const owners = new Map<number, { userId: string; name: string | null }>();
  if (ids.length) {
    const found = await pool.query(
      `SELECT g.CharacterId AS id, g.UserId::text AS "userId", x.UserName AS name
       FROM GachaCards g LEFT JOIN UserXP x ON x.GuildId = g.GuildId AND x.UserId = g.UserId
       WHERE g.GuildId = $1 AND g.CharacterId = ANY($2::int[])`,
      [guildId, ids],
    );
    for (const row of found.rows) owners.set(row.id, { userId: row.userId, name: row.name });
  }

  return rows.map((row) => ({
    anime: row.anime,
    count: row.count,
    cover: row.cover,
    trioDone: row.trioDone,
    tier: tierFor(row.count, options)?.key ?? null,
    crown: crowned.has(row.anime),
    trio: (row.trio as TrioCharacter[]).map((character) => {
      const owner = owners.get(character.id);
      return {
        ...character,
        mine: owner?.userId === userId,
        owner: owner && owner.userId !== userId ? (owner.name ?? "?") : null,
      };
    }),
  }));
}
