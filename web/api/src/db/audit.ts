import type { Request } from "express";

import { pool } from "./pool.js";

/** Note une modification faite depuis le site (l'historique du bot utilise la même table). */
export async function audit(req: Request, guildId: string, action: string, details: object = {}) {
  const user = req.session.user!;

  await pool.query(
    `INSERT INTO AuditLog (GuildId, ActorId, ActorName, Source, Action, Details)
     VALUES ($1, $2, $3, 'site', $4, $5::jsonb)`,
    [guildId, user.id, user.global_name ?? user.username, action, JSON.stringify(details)],
  );
}

export async function getAudit(guildId: string | null, limit = 50) {
  const { rows } = await pool.query(
    `SELECT Id::text AS id, GuildId::text AS "guildId", ActorId::text AS "actorId", ActorName AS "actorName",
            Source AS source, Action AS action, Details AS details, CreatedAt AS "createdAt"
     FROM AuditLog WHERE ($1::bigint IS NULL OR GuildId = $1)
     ORDER BY CreatedAt DESC LIMIT $2`,
    [guildId, limit],
  );

  return rows;
}
