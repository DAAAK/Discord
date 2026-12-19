import type { PoolClient } from "pg";

import { pool } from "./pool.js";

export interface TrackInput {
  title: string;
  url: string;
  uploader?: string | null;
  duration?: number | null;
  thumbnail?: string | null;
}

/** Les playlists d'un serveur (mêmes tables que /playlist-* du bot). */
export async function listPlaylists(guildId: string) {
  const { rows } = await pool.query(
    `SELECT p.Id::text AS id, p.Name AS name, p.UserId::text AS "userId", p.CreatedAt AS "createdAt",
            COUNT(t.Id)::int AS "trackCount", COALESCE(SUM(t.Duration), 0)::int AS duration
     FROM Playlists p LEFT JOIN PlaylistTracks t ON t.PlaylistId = p.Id
     WHERE p.GuildId = $1 GROUP BY p.Id ORDER BY LOWER(p.Name)`,
    [guildId],
  );

  return rows;
}

/** null si le nom est déjà pris sur ce serveur (sans tenir compte des majuscules). */
export async function createPlaylist(guildId: string, userId: string, name: string) {
  const { rows } = await pool.query(
    `INSERT INTO Playlists (GuildId, UserId, Name) VALUES ($1, $2, $3)
     ON CONFLICT (GuildId, LOWER(Name)) DO NOTHING RETURNING Id::text AS id, Name AS name`,
    [guildId, userId, name],
  );

  return rows[0] ?? null;
}

/** "missing" si la playlist n'existe pas, "taken" si le nom est déjà utilisé. */
export async function renamePlaylist(guildId: string, id: string, name: string) {
  try {
    const { rowCount } = await pool.query("UPDATE Playlists SET Name = $3 WHERE GuildId = $1 AND Id = $2", [
      guildId,
      id,
      name,
    ]);
    return rowCount === 1 ? "ok" : "missing";
  } catch (error) {
    if ((error as { code?: string }).code === "23505") return "taken";
    throw error;
  }
}

export async function deletePlaylist(guildId: string, id: string) {
  const { rowCount } = await pool.query("DELETE FROM Playlists WHERE GuildId = $1 AND Id = $2", [guildId, id]);
  return rowCount === 1;
}

export async function playlistExists(guildId: string, id: string) {
  const { rowCount } = await pool.query("SELECT 1 FROM Playlists WHERE GuildId = $1 AND Id = $2", [guildId, id]);
  return rowCount === 1;
}

export async function getTracks(playlistId: string) {
  const { rows } = await pool.query(
    `SELECT Id::text AS id, Title AS title, Url AS url, Uploader AS uploader, Duration AS duration,
            Thumbnail AS thumbnail, Position AS position
     FROM PlaylistTracks WHERE PlaylistId = $1 ORDER BY Position`,
    [playlistId],
  );

  return rows;
}

/** Ajoute des morceaux à la fin ; retourne le nombre ajouté. */
export async function addTracks(playlistId: string, tracks: TrackInput[]) {
  return inTransaction(async (client) => {
    // Verrou sur la playlist : deux ajouts simultanés ne prennent pas la même position.
    await client.query("SELECT 1 FROM Playlists WHERE Id = $1 FOR UPDATE", [playlistId]);
    const { rows } = await client.query(
      "SELECT COALESCE(MAX(Position), 0) AS last FROM PlaylistTracks WHERE PlaylistId = $1",
      [playlistId],
    );
    let position = Number(rows[0].last);

    for (const track of tracks) {
      position += 1;
      await client.query(
        `INSERT INTO PlaylistTracks (PlaylistId, Title, Url, Uploader, Duration, Thumbnail, Position)
         VALUES ($1, $2, $3, $4, $5, $6, $7)`,
        [playlistId, track.title, track.url, track.uploader ?? "Inconnu", track.duration ?? null, track.thumbnail ?? null, position],
      );
    }

    return tracks.length;
  });
}

export async function removeTrack(playlistId: string, trackId: string) {
  return inTransaction(async (client) => {
    const { rowCount } = await client.query("DELETE FROM PlaylistTracks WHERE PlaylistId = $1 AND Id = $2", [
      playlistId,
      trackId,
    ]);
    if (rowCount !== 1) return false;

    await renumber(client, playlistId, null);
    return true;
  });
}

/** Nouvel ordre : la liste complète des IDs des morceaux. false si elle ne correspond pas. */
export async function reorderTracks(playlistId: string, trackIds: string[]) {
  return inTransaction(async (client) => {
    const { rows } = await client.query("SELECT Id::text AS id FROM PlaylistTracks WHERE PlaylistId = $1", [playlistId]);
    const current = new Set(rows.map((row) => row.id));

    if (current.size !== trackIds.length || new Set(trackIds).size !== trackIds.length || !trackIds.every((id) => current.has(id))) {
      return false;
    }

    await renumber(client, playlistId, trackIds);
    return true;
  });
}

/** Positions 1, 2, 3… (dans l'ordre donné, sinon l'ordre actuel), sans conflit avec l'index unique. */
async function renumber(client: PoolClient, playlistId: string, order: string[] | null) {
  await client.query("UPDATE PlaylistTracks SET Position = -Position WHERE PlaylistId = $1", [playlistId]);
  await client.query(
    `UPDATE PlaylistTracks t SET Position = o.rank
     FROM (SELECT Id, ROW_NUMBER() OVER (ORDER BY
             COALESCE(array_position($2::bigint[], Id), 0), -Position) AS rank
           FROM PlaylistTracks WHERE PlaylistId = $1) o
     WHERE t.Id = o.Id`,
    [playlistId, order ?? []],
  );
}

async function inTransaction<T>(work: (client: PoolClient) => Promise<T>): Promise<T> {
  const client = await pool.connect();

  try {
    await client.query("BEGIN");
    const result = await work(client);
    await client.query("COMMIT");
    return result;
  } catch (error) {
    await client.query("ROLLBACK");
    throw error;
  } finally {
    client.release();
  }
}
