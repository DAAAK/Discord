import { timingSafeEqual } from "node:crypto";

import express, { Router } from "express";

import { BotUnavailable, botUpload } from "../bot-api.js";
import { config } from "../config.js";

/**
 * Envoi automatique des clips Medal : le programme du PC (tools/medal-watcher) coupe le clip et
 * l'envoie ici avec sa clé (CLIP_UPLOAD_KEYS). Le bot le poste dans le salon des clips du serveur,
 * au nom du membre lié à la clé : ni session, ni serveur ou membre choisis par le programme.
 *
 * POST /api/clips/upload?title=&game=&seconds=  (Authorization: Bearer <clé>, corps : la vidéo mp4)
 */
export const clipsRouter = Router();

const MAX_BYTES = "100mb"; // la plus grande limite d'envoi de Discord (serveur niveau 3)
const POST_TIMEOUT = 6 * 60_000; // le bot peut devoir recompresser, un clip à la fois

function same(given: string, expected: string): boolean {
  const a = Buffer.from(given);
  const b = Buffer.from(expected);
  return a.length === b.length && timingSafeEqual(a, b);
}

/** Le serveur et le membre liés à cette clé, sinon null. */
export function uploader(header: string | undefined) {
  const given = (header ?? "").replace(/^Bearer /, "");
  return config.clipUploadKeys.find((entry) => same(given, entry.key)) ?? null;
}

clipsRouter.post("/upload", express.raw({ type: () => true, limit: MAX_BYTES }), async (req, res) => {
  const owner = uploader(req.headers.authorization);
  if (!owner) {
    res.status(401).json({ error: "Clé d'envoi invalide" });
    return;
  }
  if (!Buffer.isBuffer(req.body) || req.body.length === 0) {
    res.status(400).json({ error: "Vidéo attendue dans le corps de la requête" });
    return;
  }

  const seconds = Number(req.query.seconds);
  if (!Number.isFinite(seconds) || seconds <= 0 || seconds > 600) {
    res.status(400).json({ error: "Durée (seconds) attendue" });
    return;
  }

  try {
    const { status, body } = await botUpload<{ url: string; channel: string }>("/clips/upload", {
      guild: owner.guild,
      user: owner.user,
      seconds: String(seconds),
      title: String(req.query.title ?? "").slice(0, 100),
      game: String(req.query.game ?? "").slice(0, 100),
    }, req.body, POST_TIMEOUT);
    res.status(status).json(body);
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: "Le bot ne répond pas : réessaie dans un instant" });
  }
});
