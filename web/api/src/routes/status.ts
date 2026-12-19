import { Router } from "express";

import { BotUnavailable, botJson } from "../bot-api.js";

/** Page de statut publique : le bot est-il en ligne ? (aucune donnée privée) */
export const statusRouter = Router();

let last: { at: number; value: unknown } | null = null;

statusRouter.get("/", async (_req, res) => {
  // Petit cache : la page se rafraîchit toute seule, inutile d'interroger le bot à chaque visite.
  if (last && Date.now() - last.at < 5_000) {
    res.json(last.value);
    return;
  }

  let value: Record<string, unknown>;

  try {
    const { status, body } = await botJson<Record<string, unknown>>("/health", {}, 5_000);
    value = status === 200 ? { reachable: true, ...body } : { reachable: false, online: false, error: body.error };
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    value = { reachable: false, online: false, error: error.message };
  }

  last = { at: Date.now(), value };
  res.json(value);
});
