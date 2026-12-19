import { Router } from "express";

import { getModuleOptions } from "../db/options.js";
import { getLeaderboard, levelForXp } from "../db/xp.js";
import { botGuilds, guildMembers } from "../discord/bot.js";
import { cached } from "../discord/rest.js";
import type { Member } from "../discord/types.js";

/** Pages publiques, sans connexion : seulement ce que le serveur a choisi de partager. */
export const publicRouter = Router();

const SIZE = 100;

function avatarUrl(userId: string, member?: Member): string {
  const hash = member?.user?.avatar;
  if (hash) return `https://cdn.discordapp.com/avatars/${userId}/${hash}.${hash.startsWith("a_") ? "gif" : "png"}?size=64`;
  return `https://cdn.discordapp.com/embed/avatars/${Number((BigInt(userId) >> 22n) % 6n)}.png`;
}

/** Progression vers le niveau suivant, en % (même formule que le bot : niveau = √(xp / 10)). */
function progress(xp: number): number {
  const level = levelForXp(xp);
  const start = 10 * level ** 2;
  const end = 10 * (level + 1) ** 2;
  return Math.min(100, Math.max(0, Math.round(((xp - start) / (end - start)) * 100)));
}

async function buildLeaderboard(guildId: string, guildInfo: { name: string; icon: string | null; approximate_member_count?: number }) {
  const { members: rows } = await getLeaderboard(guildId, "", 0, SIZE * 2);

  // Avatars et pseudos à jour ; les membres partis et les bots ne sont pas classés
  let present: Map<string, Member> | null = null;
  try {
    present = new Map((await guildMembers(guildId)).filter((m) => m.user && !m.user.bot).map((m) => [m.user!.id, m]));
  } catch (error) {
    console.error("⚠️ Classement public : membres indisponibles, affichage sans avatars", error);
  }

  const members = rows
    .filter((row) => !present || present.has(row.userId))
    .slice(0, SIZE)
    .map((row, index) => {
      const member = present?.get(row.userId);
      const name = member?.nick ?? member?.user?.global_name ?? member?.user?.username ?? row.userName;
      return { rank: index + 1, name, avatar: avatarUrl(row.userId, member), level: row.level, xp: row.xp, progress: progress(row.xp) };
    });

  return {
    guild: { id: guildId, name: guildInfo.name, icon: guildInfo.icon, memberCount: guildInfo.approximate_member_count ?? null },
    members,
  };
}

publicRouter.get("/leaderboard/:guildId", async (req, res) => {
  const guildId = String(req.params.guildId);
  const guildInfo = /^\d{1,20}$/.test(guildId) ? (await botGuilds()).find((g) => g.id === guildId) : undefined;

  // Même réponse si le serveur n'existe pas ou n'a pas activé le classement public : rien ne fuit.
  if (!guildInfo || (await getModuleOptions(guildId, "xp")).publicLeaderboard !== true) {
    res.status(404).json({ error: "Ce classement n'est pas public" });
    return;
  }

  res.set("Cache-Control", "public, max-age=60");
  res.json(await cached(`public:leaderboard:${guildId}`, 60, () => buildLeaderboard(guildId, guildInfo)));
});
