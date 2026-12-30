import { Router } from "express";

import { audit } from "../../db/audit.js";
import { baseDraftCharacter, DEFAULT_RARITY, DRAFT, DRAFT_RARITIES, DRAFT_STATS, RARITY_INFO, listDraftCharacters, resetDraftCharacter, saveDraftCharacter } from "../../db/draft.js";
import { guildIdOf } from "./params.js";

/** Onglet Draft : persos du /draft à l'aveugle et leurs stats (1 à 10), modifiables par serveur. */
export const draftRouter = Router({ mergeParams: true });

const ANILIST = "https://graphql.anilist.co";
const SEARCH = `query ($search: String) { Page(perPage: 10) { characters(search: $search, sort: FAVOURITES_DESC) {
  id name { full } image { large } media(perPage: 10, sort: POPULARITY_DESC) { edges { characterRole node { title { romaji english } } } } } } }`;

interface AniListCharacter {
  id: number;
  name: { full: string };
  image: { large: string | null } | null;
  media: { edges: { characterRole: string; node: { title: { romaji: string | null; english: string | null } } }[] };
}

draftRouter.get("/", async (req, res) => {
  res.json({ stats: DRAFT.stats, rarities: RARITY_INFO, characters: await listDraftCharacters(guildIdOf(req)) });
});

/** GET /draft/search?q= : persos AniList (pour en ajouter un au draft). */
draftRouter.get("/search", async (req, res) => {
  const search = String(req.query.q ?? "").trim().slice(0, 80);
  if (search.length < 2) {
    res.json([]);
    return;
  }
  try {
    const response = await fetch(ANILIST, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ query: SEARCH, variables: { search } }),
      signal: AbortSignal.timeout(10_000),
    });
    if (!response.ok) throw new Error(`AniList ${response.status}`);
    const data = (await response.json()) as { data?: { Page?: { characters?: AniListCharacter[] } } };
    res.json((data.data?.Page?.characters ?? []).map((c) => {
      // Son anime : le plus populaire où il n'est pas un simple figurant (caméo : rôle BACKGROUND)
      const edges = c.media.edges;
      const title = (edges.find((e) => e.characterRole !== "BACKGROUND") ?? edges[0])?.node.title;
      return { id: c.id, name: c.name.full, anime: title?.english ?? title?.romaji ?? null, image: c.image?.large ?? null };
    }));
  } catch {
    res.status(502).json({ error: "AniList ne répond pas, réessaie dans un moment." });
  }
});

/** Valide { name, anime, image, stats } ; retourne un message d'erreur ou le perso. */
function characterOf(id: number, body: Record<string, unknown>) {
  const base = baseDraftCharacter(id);
  const name = String(body.name ?? base?.name ?? "").trim().slice(0, 100);
  if (!Number.isInteger(id) || id <= 0) return "Identifiant AniList invalide";
  if (!name) return "Le nom du perso est obligatoire";
  const source = (body.stats ?? {}) as Record<string, unknown>;
  const stats: Record<string, number> = {};
  for (const key of DRAFT_STATS) {
    const value = Number(source[key]);
    if (!Number.isInteger(value) || value < 1 || value > 10) return `La stat « ${key} » doit être un nombre entier de 1 à 10`;
    stats[key] = value;
  }
  const rarity = String(body.rarity ?? base?.rarity ?? DEFAULT_RARITY);
  if (!DRAFT_RARITIES.includes(rarity)) return "Rareté inconnue";
  const text = (value: unknown, fallback: string | null | undefined) =>
    value === undefined ? (fallback ?? null) : value ? String(value).slice(0, 300) : null;
  return { id, name, anime: text(body.anime, base?.anime), image: text(body.image, base?.image), rarity, stats };
}

/** PUT /draft/:id : stats d'un perso (ajouté s'il n'y était pas). { removed: true } le retire du jeu. */
draftRouter.put("/:characterId", async (req, res) => {
  const guildId = guildIdOf(req);
  const id = Number(req.params.characterId);
  const removed = req.body?.removed === true;
  const current = (await listDraftCharacters(guildId)).find((c) => c.id === id);
  const character = characterOf(id, { ...(current ?? {}), ...(req.body ?? {}), stats: req.body?.stats ?? current?.stats });
  if (typeof character === "string") {
    res.status(400).json({ error: character });
    return;
  }
  await saveDraftCharacter(guildId, character, removed);
  await audit(req, guildId, removed ? "draft.remove" : "draft.update", { id, name: character.name, rarity: character.rarity, ...character.stats });
  res.json({ ...character, base: Boolean(baseDraftCharacter(id)), changed: true, removed });
});

/** DELETE /draft/:id : annule les changements du serveur (stats de départ, ou perso ajouté supprimé). */
draftRouter.delete("/:characterId", async (req, res) => {
  const guildId = guildIdOf(req);
  const id = Number(req.params.characterId);
  if (!(await resetDraftCharacter(guildId, id))) {
    res.status(404).json({ error: "Rien à annuler pour ce perso" });
    return;
  }
  await audit(req, guildId, "draft.reset", { id });
  res.status(204).end();
});
