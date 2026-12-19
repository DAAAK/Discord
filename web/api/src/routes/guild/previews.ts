import { Router } from "express";

import { BotUnavailable, botApi } from "../../bot-api.js";
import { guildIdOf } from "./params.js";

/** Aperçus des cartes avec la vraie photo de la personne connectée (générés par le bot). */
export const previewsRouter = Router({ mergeParams: true });

const LANGUAGES = new Set(["fr", "en"]);
const CARDS = new Set(["welcome", "rank", "profile"]);

previewsRouter.get("/:card", async (req, res) => {
  const card = req.params.card;

  if (!CARDS.has(card)) {
    res.status(404).json({ error: "Carte inconnue" });
    return;
  }

  const language = String(req.query.language ?? "");
  const query = {
    guild: guildIdOf(req),
    user: req.session.user!.id,
    language: LANGUAGES.has(language) ? language : undefined,
    joining: req.query.joining === "0" ? "0" : "1",
    message: String(req.query.message ?? "").slice(0, 200),
  };

  try {
    const response = await botApi(`/preview/${card}`, query);

    if (!response.ok) {
      res.status(response.status).json(await response.json().catch(() => ({ error: "Aperçu impossible" })));
      return;
    }

    res.type("png").set("Cache-Control", "no-store").send(Buffer.from(await response.arrayBuffer()));
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: error.message });
  }
});
