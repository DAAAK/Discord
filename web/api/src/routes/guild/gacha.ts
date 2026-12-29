import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import type { Request, Response } from "express";

import { getGachaCollectors, getGachaTrioRanking, getGachaValueRanking } from "../../db/gacha.js";
import { TIER_LIST, getAnimeLeaders } from "../../db/gacha-tiers.js";
import { getModuleOptions } from "../../db/options.js";
import { guildIdOf } from "./params.js";

// Mêmes raretés que le bot (shared/gacha.json) : tranches de popularité, XP par défaut, points.
// Les chances sont un réglage du serveur (chanceMythic… du module gacha).
export const GACHA = JSON.parse(readFileSync(fileURLToPath(new URL("../../../../../shared/gacha.json", import.meta.url)), "utf-8"));

const POINTS: Record<string, number> = Object.fromEntries(
  (GACHA.rarities as { key: string; points?: number }[]).map((r) => [r.key, r.points ?? 1]),
);

/** GET /gacha : raretés + classements du serveur (collectionneurs, valeur de collection, trios réunis). */
/** chanceMythic, chanceCommon… */
export function chanceKey(rarity: string): string {
  return "chance" + rarity[0].toUpperCase() + rarity.slice(1);
}

/** Les raretés avec les chances (%) réglées pour ce serveur. */
export function raritiesWithChances(options: Record<string, unknown>) {
  return (GACHA.rarities as { key: string }[]).map((r) => ({ ...r, chance: Number(options[chanceKey(r.key)] ?? 0) }));
}

export async function gachaOverview(req: Request, res: Response) {
  const guildId = guildIdOf(req);
  const options = await getModuleOptions(guildId, "gacha");
  const [collectors, value, trios, animeLeaders] = await Promise.all([
    getGachaCollectors(guildId),
    getGachaValueRanking(guildId, POINTS),
    getGachaTrioRanking(guildId),
    getAnimeLeaders(guildId, options),
  ]);
  res.json({ pool: GACHA.pool, rarities: raritiesWithChances(options), tiers: TIER_LIST, collectors, value, trios, animeLeaders });
}
