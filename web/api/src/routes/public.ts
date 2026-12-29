import { Router, type Request } from "express";

import { BotUnavailable, botApi } from "../bot-api.js";
import { economyCurrency, getBadges, getWallet } from "../db/economy.js";
import { getModuleOptions } from "../db/options.js";
import { getGuildSettings } from "../db/settings.js";
import { getPublicAnimes } from "../db/gacha-animes.js";
import { TIER_LIST } from "../db/gacha-tiers.js";
import { getPublicProfile } from "../db/public-profile.js";
import { guild } from "../discord/bot.js";
import { isMemberOf } from "../access.js";
import { guildMember, memberAvatar, memberName, type GuildMember } from "../discord/members.js";
import { DiscordError } from "../discord/rest.js";
import { GACHA } from "./guild/gacha.js";

/**
 * Pages publiques des membres (sans connexion) : /u/:guildId/:userId sur le site.
 * Seulement si le serveur ne les a pas désactivées (Général > Pages publiques) et si la personne
 * est encore membre du serveur.
 */
export const publicRouter = Router();

const ID = /^\d{1,20}$/;
const CARD_SECONDS = 600;
const cards = new Map<string, { expires: number; png: Buffer }>();

/** Le membre, ou null (identifiants invalides, pages désactivées, plus membre du serveur). */
async function visibleMember(req: Request, guildId: string, userId: string): Promise<GuildMember | null> {
  if (!ID.test(guildId) || !ID.test(userId)) return null;

  try {
    const options = await getModuleOptions(guildId, "general");
    // Pages publiques désactivées : seulement pour les membres connectés du serveur
    if (options.publicProfiles === false && !(await isMemberOf(req, guildId))) return null;
    return await guildMember(guildId, userId);
  } catch (error) {
    if (error instanceof DiscordError && error.status < 500) return null; // pas sur ce serveur
    throw error;
  }
}

publicRouter.get("/members/:guildId/:userId", async (req, res) => {
  const { guildId, userId } = req.params;
  const found = await visibleMember(req, guildId, userId);

  if (!found) {
    res.status(404).json({ error: "Page introuvable" });
    return;
  }

  const [server, profile, settings, economy, wallet, badges, animes] = await Promise.all([
    guild(guildId),
    getPublicProfile(guildId, userId),
    getGuildSettings(guildId),
    getModuleOptions(guildId, "economy"),
    getWallet(guildId, userId),
    getBadges(guildId, userId),
    getPublicAnimes(guildId, userId),
  ]);
  const currency = economyCurrency(settings?.modules ?? null, economy);
  res.set("Cache-Control", "private, max-age=60").json({
    guild: {
      id: guildId,
      name: server.name,
      icon: server.icon ? `https://cdn.discordapp.com/icons/${guildId}/${server.icon}.png?size=128` : null,
    },
    member: {
      id: userId,
      name: memberName(found),
      avatar: memberAvatar(guildId, found).replace("size=128", "size=256"),
    },
    ...profile,
    // Pièces : seulement si le module Économie est activé
    economy: currency ? { ...currency, ...wallet } : null,
    badges,
    animes,
    rarities: GACHA.rarities,
    tiers: TIER_LIST,
  });
});

/** La carte /profile du membre, générée par le bot (gardée 10 min : pas un rendu par visite). */
publicRouter.get("/members/:guildId/:userId/card.png", async (req, res) => {
  const { guildId, userId } = req.params;
  const key = `${guildId}:${userId}`;
  const hit = cards.get(key);

  if (!(await visibleMember(req, guildId, userId))) {
    res.status(404).json({ error: "Page introuvable" });
    return;
  }
  if (hit && hit.expires > Date.now()) {
    res.type("png").set("Cache-Control", `private, max-age=${CARD_SECONDS}`).send(hit.png);
    return;
  }

  try {
    const response = await botApi("/preview/profile", { guild: guildId, user: userId });
    if (!response.ok) {
      res.status(response.status === 404 ? 404 : 502).json({ error: "Carte indisponible" });
      return;
    }

    const png = Buffer.from(await response.arrayBuffer());
    if (cards.size > 500) cards.clear(); // garde la mémoire sous contrôle
    cards.set(key, { expires: Date.now() + CARD_SECONDS * 1000, png });
    res.type("png").set("Cache-Control", `private, max-age=${CARD_SECONDS}`).send(png);
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: error.message });
  }
});
