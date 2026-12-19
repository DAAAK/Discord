import { Router } from "express";

import { isMemberOf, memberGuilds, requireLogin } from "../access.js";
import { economyCurrency, getBalances } from "../db/economy.js";
import { getModuleOptions } from "../db/options.js";
import { getGuildSettings } from "../db/settings.js";
import { getMemberStats } from "../db/public-profile.js";
import { guild } from "../discord/bot.js";
import { guildMembers, memberAvatar, memberName } from "../discord/members.js";

/** Pour les membres connectés : leurs serveurs, et la liste des membres de chacun. */
export const membersRouter = Router();

membersRouter.use(requireLogin);

const PAGE = 60;
const guildIcon = (id: string, icon: string | null) => (icon ? `https://cdn.discordapp.com/icons/${id}/${icon}.png?size=128` : null);

/** GET /api/members : les serveurs (avec le bot) dont je suis membre → lien vers mon profil sur chacun. */
membersRouter.get("/", async (req, res) => {
  const guilds = await memberGuilds(req);

  res.json(
    guilds
      .map((g) => ({ id: g.id, name: g.name, icon: guildIcon(g.id, g.icon) }))
      .sort((a, b) => a.name.localeCompare(b.name)),
  );
});

/** GET /api/members/:guildId?search=&offset=&sort=coins : membres du serveur, les mieux classés d'abord. */
membersRouter.get("/:guildId", async (req, res) => {
  const guildId = req.params.guildId;

  if (!/^\d{1,20}$/.test(guildId) || !(await isMemberOf(req, guildId))) {
    res.status(403).json({ error: "Réservé aux membres de ce serveur" });
    return;
  }

  const [server, members, stats, options, balances, settings, economy] = await Promise.all([
    guild(guildId),
    guildMembers(guildId),
    getMemberStats(guildId),
    getModuleOptions(guildId, "general"),
    getBalances(guildId),
    getGuildSettings(guildId),
    getModuleOptions(guildId, "economy"),
  ]);
  const currency = economyCurrency(settings?.modules ?? null, economy);
  // sort=coins : les plus riches d'abord (si l'économie est activée), sinon le classement XP
  const byCoins = req.query.sort === "coins" && currency !== null;
  const search = String(req.query.search ?? "").trim().toLowerCase().slice(0, 100);
  const offset = Math.max(0, Number(req.query.offset) || 0);

  const list = members
    .map((member) => {
      const id = member.user.id;
      const s = stats.get(id);
      return {
        id,
        name: memberName(member),
        username: member.user.username,
        avatar: memberAvatar(guildId, member),
        level: s?.level ?? 0,
        xp: s?.xp ?? 0,
        rank: s?.rank ?? null,
        cards: s?.cards ?? 0,
        quizWins: s?.quizWins ?? 0,
        coins: currency ? balances.get(id) ?? 0 : null,
      };
    })
    .filter((m) => !search || m.name.toLowerCase().includes(search) || m.username.toLowerCase().includes(search))
    .sort(
      (a, b) =>
        (byCoins ? (b.coins ?? 0) - (a.coins ?? 0) : (a.rank ?? Infinity) - (b.rank ?? Infinity)) ||
        a.name.localeCompare(b.name),
    );

  res.json({
    guild: { id: guildId, name: server.name, icon: guildIcon(guildId, server.icon) },
    publicProfiles: options.publicProfiles !== false,
    currency,
    total: list.length,
    members: list.slice(offset, offset + PAGE),
  });
});
