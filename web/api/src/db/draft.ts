import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { pool } from "./pool.js";

/** Persos de départ du /draft et leurs stats (shared/draft.json, le même fichier que le bot). */
export const DRAFT = JSON.parse(readFileSync(fileURLToPath(new URL("../../../../shared/draft.json", import.meta.url)), "utf-8")) as {
  stats: { key: string; emoji: string; fr: string; en: string }[];
  characters: ({ id: number; name: string; anime: string | null; image: string | null; rarity: string } & Record<string, unknown>)[];
};
/** Raretés du gacha (shared/gacha.json), de la plus rare à la plus courante : mythic, legendary, epic, rare, common */
export const RARITY_INFO: { key: string; label: string; labelEn: string; emoji: string }[] = JSON.parse(
  readFileSync(fileURLToPath(new URL("../../../../shared/gacha.json", import.meta.url)), "utf-8"),
).rarities.map(({ key, label, labelEn, emoji }: Record<string, string>) => ({ key, label, labelEn, emoji }));
export const DRAFT_RARITIES = RARITY_INFO.map((r) => r.key);
/** Perso ajouté sans rareté connue */
export const DEFAULT_RARITY = "epic";
export const DRAFT_STATS = DRAFT.stats.map((stat) => stat.key);

export interface DraftCharacter {
  id: number;
  name: string;
  anime: string | null;
  image: string | null;
  rarity: string;
  stats: Record<string, number>;
  /** Perso de shared/draft.json (sinon : ajouté par le serveur) */
  base: boolean;
  /** Stats ou infos changées pour ce serveur (ligne dans DraftCharacters) */
  changed: boolean;
  removed: boolean;
}

function statsOf(source: Record<string, unknown>): Record<string, number> {
  return Object.fromEntries(DRAFT_STATS.map((key) => [key, Number(source[key] ?? 1)]));
}

/** Tous les persos du draft pour ce serveur : ceux du fichier, avec les changements du serveur par-dessus. */
export async function listDraftCharacters(guildId: string): Promise<DraftCharacter[]> {
  const characters = new Map<number, DraftCharacter>(
    DRAFT.characters.map((c) => [c.id, { id: c.id, name: c.name, anime: c.anime, image: c.image, rarity: c.rarity ?? DEFAULT_RARITY, stats: statsOf(c), base: true, changed: false, removed: false }]),
  );
  const { rows } = await pool.query(
    `SELECT CharacterId::int AS id, Name AS name, Anime AS anime, Image AS image, Rarity AS rarity, Stats AS stats, Removed AS removed
     FROM DraftCharacters WHERE GuildId = $1`,
    [guildId],
  );
  for (const row of rows) {
    const base = characters.get(row.id);
    const rarity = DRAFT_RARITIES.includes(row.rarity) ? row.rarity : (base?.rarity ?? DEFAULT_RARITY);
    characters.set(row.id, { ...row, rarity, stats: statsOf(row.stats), base: Boolean(base), changed: true });
  }
  return [...characters.values()];
}

export function baseDraftCharacter(id: number) {
  return DRAFT.characters.find((c) => c.id === id);
}

/** Ajoute ou remplace un perso pour ce serveur (removed : le retire du jeu). */
export async function saveDraftCharacter(
  guildId: string,
  character: { id: number; name: string; anime: string | null; image: string | null; rarity: string; stats: Record<string, number> },
  removed = false,
) {
  await pool.query(
    `INSERT INTO DraftCharacters (GuildId, CharacterId, Name, Anime, Image, Stats, Removed, Rarity)
     VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8)
     ON CONFLICT (GuildId, CharacterId) DO UPDATE SET Name = $3, Anime = $4, Image = $5, Stats = $6::jsonb,
       Removed = $7, Rarity = $8, UpdatedAt = NOW()`,
    [guildId, character.id, character.name, character.anime, character.image, JSON.stringify(character.stats), removed, character.rarity],
  );
}

/** Efface le changement du serveur : un perso du fichier revient à ses stats de départ, un perso ajouté disparaît. */
export async function resetDraftCharacter(guildId: string, id: number): Promise<boolean> {
  const { rowCount } = await pool.query("DELETE FROM DraftCharacters WHERE GuildId = $1 AND CharacterId = $2", [guildId, id]);
  return (rowCount ?? 0) > 0;
}
