import { Router } from "express";

import { audit } from "../../db/audit.js";
import { BotUnavailable, botPost } from "../../bot-api.js";
import { guild as fetchGuild } from "../../discord/bot.js";
import { guildIdOf } from "./params.js";

/** Remises à zéro (XP, économie, gacha, délais gacha) : seulement le propriétaire du serveur. Faites par le bot (rôles de niveau retirés). */
export const resetsRouter = Router({ mergeParams: true });

const KINDS = ["xp", "economy", "gacha", "timers"];

resetsRouter.post("/:kind", async (req, res) => {
  const guildId = guildIdOf(req);
  const kind = String(req.params.kind);
  const userId = req.body?.userId ?? null;

  if ((await fetchGuild(guildId)).owner_id !== req.session.user!.id) {
    res.status(403).json({ error: "Réservé au propriétaire du serveur" });
    return;
  }
  if (!KINDS.includes(kind)) {
    res.status(404).json({ error: "Remise à zéro inconnue" });
    return;
  }
  if (userId !== null && (typeof userId !== "string" || !/^\d{1,20}$/.test(userId))) {
    res.status(400).json({ error: "Membre invalide" });
    return;
  }

  try {
    const result = await botPost<{ count: number }>(`/reset/${kind}`, { guild: guildId, user: userId });
    if (result.status !== 200) {
      res.status(result.status).json({ error: result.body.error ?? "Erreur du bot" });
      return;
    }
    // Mêmes lignes d'historique que /reset-xp et /reset-economy sur Discord
    await audit(req, guildId, userId ? `${kind}.reset` : `${kind}.reset_all`,
      userId ? { userId } : { members: result.body.count });
    res.json({ count: result.body.count });
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: "Le bot ne répond pas : réessaie dans un instant" });
  }
});
