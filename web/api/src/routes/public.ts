import { Router } from "express";

import { BotUnavailable, botApi } from "../bot-api.js";
import { getModuleOptions } from "../db/options.js";
import { getPublicProfile } from "../db/public-profile.js";
import { guild } from "../discord/bot.js";
import { DiscordError, cached, discord } from "../discord/rest.js";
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

interface GuildMember {
  nick?: string | null;
  avatar?: string | null;
  user: { id: string; username: string; global_name?: string | null; avatar?: string | null };
}

const member = (guildId: string, userId: string) =>
  cached(`public:${guildId}:${userId}`, 300, () =>
    discord<GuildMember>(`/guilds/${guildId}/members/${userId}`, { bot: true }),
  );

function avatarUrl(guildId: string, m: GuildMember): string {
  const id = m.user.id;
  if (m.avatar) return `https://cdn.discordapp.com/guilds/${guildId}/users/${id}/avatars/${m.avatar}.png?size=256`;
  if (m.user.avatar) return `https://cdn.discordapp.com/avatars/${id}/${m.user.avatar}.png?size=256`;
  return `https://cdn.discordapp.com/embed/avatars/${Number((BigInt(id) >> 22n) % 6n)}.png`;
}

/** Le membre, ou null (identifiants invalides, pages désactivées, plus membre du serveur). */
async function visibleMember(guildId: string, userId: string): Promise<GuildMember | null> {
  if (!ID.test(guildId) || !ID.test(userId)) return null;

  try {
    const options = await getModuleOptions(guildId, "general");
    if (options.publicProfiles === false) return null;
    return await member(guildId, userId);
  } catch (error) {
    if (error instanceof DiscordError && error.status < 500) return null; // pas sur ce serveur
    throw error;
  }
}

publicRouter.get("/members/:guildId/:userId", async (req, res) => {
  const { guildId, userId } = req.params;
  const found = await visibleMember(guildId, userId);

  if (!found) {
    res.status(404).json({ error: "Page introuvable" });
    return;
  }

  const [server, profile] = await Promise.all([guild(guildId), getPublicProfile(guildId, userId)]);
  res.set("Cache-Control", "public, max-age=60").json({
    guild: {
      id: guildId,
      name: server.name,
      icon: server.icon ? `https://cdn.discordapp.com/icons/${guildId}/${server.icon}.png?size=128` : null,
    },
    member: {
      id: userId,
      name: found.nick ?? found.user.global_name ?? found.user.username,
      avatar: avatarUrl(guildId, found),
    },
    ...profile,
    rarities: GACHA.rarities,
  });
});

/** La carte /profile du membre, générée par le bot (gardée 10 min : pas un rendu par visite). */
publicRouter.get("/members/:guildId/:userId/card.png", async (req, res) => {
  const { guildId, userId } = req.params;
  const key = `${guildId}:${userId}`;
  const hit = cards.get(key);

  if (hit && hit.expires > Date.now()) {
    res.type("png").set("Cache-Control", `public, max-age=${CARD_SECONDS}`).send(hit.png);
    return;
  }
  if (!(await visibleMember(guildId, userId))) {
    res.status(404).json({ error: "Page introuvable" });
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
    res.type("png").set("Cache-Control", `public, max-age=${CARD_SECONDS}`).send(png);
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: error.message });
  }
});
