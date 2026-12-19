import type { Request, Response } from "express";

import { getServerStats } from "../../db/stats.js";
import { guildIdOf } from "./params.js";

const PERIODS = new Set([7, 30, 90, 365]);

/** GET /stats?days=30&tz=Europe/Paris : activité du serveur (graphiques de l'onglet Statistiques). */
export async function serverStats(req: Request, res: Response) {
  const days = Number(req.query.days);
  const timeZone = String(req.query.tz ?? "UTC").slice(0, 64);

  res.json(await getServerStats(guildIdOf(req), PERIODS.has(days) ? days : 30, timeZone));
}
