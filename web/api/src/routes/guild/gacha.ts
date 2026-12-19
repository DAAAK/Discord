import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import type { Request, Response } from "express";

import { getGachaCollectors } from "../../db/gacha.js";
import { guildIdOf } from "./params.js";

// Mêmes raretés que le bot (shared/gacha.json) : chances, tranches de popularité, XP.
export const GACHA = JSON.parse(readFileSync(fileURLToPath(new URL("../../../../../shared/gacha.json", import.meta.url)), "utf-8"));

/** GET /gacha : raretés + meilleurs collectionneurs du serveur. */
export async function gachaOverview(req: Request, res: Response) {
  res.json({ pool: GACHA.pool, rarities: GACHA.rarities, collectors: await getGachaCollectors(guildIdOf(req)) });
}
