import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import type { Request, Response } from "express";

import { getGachaCollectors, getGachaTrioRanking, getGachaValueRanking } from "../../db/gacha.js";
import { guildIdOf } from "./params.js";

// Mêmes raretés que le bot (shared/gacha.json) : chances, tranches de popularité, XP.
export const GACHA = JSON.parse(readFileSync(fileURLToPath(new URL("../../../../../shared/gacha.json", import.meta.url)), "utf-8"));

const POINTS: Record<string, number> = Object.fromEntries(
  (GACHA.rarities as { key: string; points?: number }[]).map((r) => [r.key, r.points ?? 1]),
);

/** GET /gacha : raretés + classements du serveur (collectionneurs, valeur de collection, trios réunis). */
export async function gachaOverview(req: Request, res: Response) {
  const guildId = guildIdOf(req);
  const [collectors, value, trios] = await Promise.all([
    getGachaCollectors(guildId),
    getGachaValueRanking(guildId, POINTS),
    getGachaTrioRanking(guildId),
  ]);
  res.json({ pool: GACHA.pool, rarities: GACHA.rarities, collectors, value, trios });
}
