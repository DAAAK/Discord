import { Router } from "express";

import { isOwner, requireLogin } from "../access.js";
import { getAudit } from "../db/audit.js";
import { pool } from "../db/pool.js";
import { botGuilds } from "../discord/bot.js";

/** Tableau de bord du propriétaire du bot : vue d'ensemble de tous les serveurs. */
export const ownerRouter = Router();

ownerRouter.use(requireLogin, async (req, res, next) => {
  if (await isOwner(req)) {
    next();
    return;
  }

  res.status(403).json({ error: "Réservé au propriétaire du bot" });
});

ownerRouter.get("/stats", async (_req, res) => {
  const guilds = await botGuilds();
  const ids = guilds.map((guild) => guild.id);

  const [configured, topCommands, usageByGuild, recent] = await Promise.all([
    pool.query(
      "SELECT GuildId::text AS id FROM GuildSettings WHERE ConfiguredAt IS NOT NULL AND GuildId = ANY($1::bigint[])",
      [ids],
    ),
    pool.query(
      `SELECT Command AS command, SUM(Uses)::int AS uses FROM CommandStats
       WHERE GuildId = ANY($1::bigint[]) GROUP BY Command ORDER BY uses DESC LIMIT 10`,
      [ids],
    ),
    pool.query(
      `SELECT GuildId::text AS id, SUM(Uses)::int AS uses FROM CommandStats
       WHERE GuildId = ANY($1::bigint[]) GROUP BY GuildId`,
      [ids],
    ),
    getAudit(null, 20),
  ]);

  const configuredIds = new Set(configured.rows.map((row) => row.id));
  const usage = new Map(usageByGuild.rows.map((row) => [row.id, row.uses]));
  const names = new Map(guilds.map((guild) => [guild.id, guild.name]));

  res.json({
    guildCount: guilds.length,
    memberCount: guilds.reduce((total, guild) => total + (guild.approximate_member_count ?? 0), 0),
    configuredCount: configuredIds.size,
    topCommands: topCommands.rows,
    guilds: guilds
      .map((guild) => ({
        id: guild.id,
        name: guild.name,
        icon: guild.icon,
        memberCount: guild.approximate_member_count ?? null,
        configured: configuredIds.has(guild.id),
        commandUses: usage.get(guild.id) ?? 0,
      }))
      .sort((a, b) => b.commandUses - a.commandUses),
    recentChanges: recent.map((entry) => ({ ...entry, guildName: names.get(entry.guildId) ?? entry.guildId })),
  });
});
