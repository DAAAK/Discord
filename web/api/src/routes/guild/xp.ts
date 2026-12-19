import { Router } from "express";

import { audit } from "../../db/audit.js";
import { deleteLevelRole, getLeaderboard, getLevelRoles, setLevelRole, setMemberXp } from "../../db/xp.js";
import { botMember, guild as fetchGuild } from "../../discord/bot.js";
import { guildRoles } from "./details.js";
import { guildIdOf } from "./params.js";

/** Classement, modification de l'XP, récompenses de niveau. */
export const xpRouter = Router({ mergeParams: true });

xpRouter.get("/xp", async (req, res) => {
  const search = String(req.query.search ?? "").slice(0, 100);
  const offset = Math.max(0, Number(req.query.offset) || 0);

  res.json(await getLeaderboard(guildIdOf(req), search, offset));
});

xpRouter.put("/xp/:userId", async (req, res) => {
  const { guildId, userId } = req.params as Record<string, string>;
  const xp = req.body?.xp;

  if (!Number.isInteger(xp) || xp < 0 || xp > 100_000_000) {
    res.status(400).json({ error: "XP : nombre entier positif" });
    return;
  }

  if (!(await setMemberXp(guildId, userId, xp))) {
    res.status(404).json({ error: "Membre introuvable dans le classement" });
    return;
  }

  await audit(req, guildId, "xp.set", { userId, xp });
  res.json({ ok: true });
});

xpRouter.get("/level-roles", async (req, res) => {
  res.json(await getLevelRoles(guildIdOf(req)));
});

xpRouter.put("/level-roles/:level", async (req, res) => {
  const { guildId } = req.params as Record<string, string>;
  const level = Number(req.params.level);
  const roleId = String(req.body?.roleId ?? "");

  if (!Number.isInteger(level) || level < 1 || level > 1000) {
    res.status(400).json({ error: "Niveau entre 1 et 1000" });
    return;
  }

  // Même règle que /level-role-add : le bot doit pouvoir donner ce rôle.
  const [guild, member] = await Promise.all([fetchGuild(guildId), botMember(guildId)]);
  const role = guildRoles(guild, member).find((r) => r.id === roleId);

  if (!role?.assignable) {
    res.status(400).json({ error: "Rôle introuvable, ou au-dessus du rôle du bot" });
    return;
  }

  await setLevelRole(guildId, level, roleId);
  await audit(req, guildId, "level_role.set", { level, role: roleId });
  res.json({ level, roleId });
});

xpRouter.delete("/level-roles/:level", async (req, res) => {
  const { guildId } = req.params as Record<string, string>;
  const level = Number(req.params.level);

  if (!(await deleteLevelRole(guildId, level))) {
    res.status(404).json({ error: "Aucune récompense à ce niveau" });
    return;
  }

  await audit(req, guildId, "level_role.delete", { level });
  res.status(204).end();
});
