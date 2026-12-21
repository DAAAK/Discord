import { Router, type Request, type Response } from "express";

import { isMemberOf, requireLogin } from "../access.js";
import { BotUnavailable, botJson, botPost } from "../bot-api.js";
import { getModuleOptions } from "../db/options.js";
import { getGuildSettings } from "../db/settings.js";
import { guild as fetchGuild, guildChannels } from "../discord/bot.js";

/**
 * Clips Medal (page « Clips » de l'espace membre) : n'importe quel membre du serveur choisit le passage
 * dans le lecteur, le bot le coupe et le poste dans le salon des clips. Les règles (durée max,
 * clips par jour, taille) sont vérifiées par le bot, comme pour /clip.
 */
export const clipsRouter = Router();

clipsRouter.use(requireLogin);

const POST_TIMEOUT = 6 * 60_000; // découpe + envoi : le bot traite un clip à la fois

async function memberGuild(req: Request, res: Response): Promise<string | null> {
  const guildId = String(req.params.guildId);
  if (!/^\d{1,20}$/.test(guildId) || !(await isMemberOf(req, guildId))) {
    res.status(403).json({ error: "Réservé aux membres de ce serveur" });
    return null;
  }
  return guildId;
}

function botDown(error: unknown, res: Response): void {
  if (!(error instanceof BotUnavailable)) throw error;
  res.status(503).json({ error: "Le bot ne répond pas : réessaie dans un instant" });
}

/** GET /api/clips/:guildId : le module est-il activé, dans quel salon, avec quelles limites. */
clipsRouter.get("/:guildId", async (req, res) => {
  const guildId = await memberGuild(req, res);
  if (!guildId) return;

  const [settings, options, server, channels] = await Promise.all([
    getGuildSettings(guildId),
    getModuleOptions(guildId, "clips"),
    fetchGuild(guildId),
    guildChannels(guildId),
  ]);
  const channelId = settings?.channels.clips;
  res.json({
    guildName: server.name,
    enabled: settings === null || settings.modules.includes("clips"),
    channel: channels.find((channel) => channel.id === channelId)?.name ?? null,
    maxSeconds: options.maxSeconds,
    dailyLimit: options.dailyLimit,
  });
});

/** GET /api/clips/:guildId/resolve?url= : titre, durée et lien de la vidéo pour le lecteur. */
clipsRouter.get("/:guildId/resolve", async (req, res) => {
  const guildId = await memberGuild(req, res);
  if (!guildId) return;

  const url = String(req.query.url ?? "").trim().slice(0, 500);
  const language = String((await getModuleOptions(guildId, "general")).language ?? "fr");
  try {
    const { status, body } = await botJson("/clips/resolve", { url, lang: language }, 30_000);
    res.status(status).json(body);
  } catch (error) {
    botDown(error, res);
  }
});

/** POST /api/clips/:guildId {url, start, end, title?} : coupé et posté par le bot → {url, channel}. */
clipsRouter.post("/:guildId", async (req, res) => {
  const guildId = await memberGuild(req, res);
  if (!guildId) return;

  const { url, start, end, title } = req.body ?? {};
  if (typeof url !== "string" || typeof start !== "number" || typeof end !== "number"
    || (title !== undefined && title !== null && typeof title !== "string")) {
    res.status(400).json({ error: "Lien, début et fin attendus" });
    return;
  }

  try {
    const { status, body } = await botPost<{ url: string; channel: string }>("/clips/post", {
      guild: guildId, user: req.session.user!.id, url: url.slice(0, 500), start, end, title: title?.slice(0, 100) || null,
    }, POST_TIMEOUT);
    res.status(status).json(body);
  } catch (error) {
    botDown(error, res);
  }
});
