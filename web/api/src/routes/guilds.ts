import { Router } from "express";

import { isOwner, managedGuilds, requireGuildAccess, requireLogin } from "../access.js";
import { getGuildSettings } from "../db/settings.js";
import { botGuilds } from "../discord/bot.js";
import { inviteUrl } from "../discord/permissions.js";
import { guildRouter } from "./guild/index.js";

export const guildsRouter = Router();

guildsRouter.use(requireLogin);

// Liste : les serveurs que je gère (+ tous ceux du bot si je suis propriétaire)
guildsRouter.get("/", async (req, res) => {
  const [mine, withBot, owner] = await Promise.all([managedGuilds(req), botGuilds(), isOwner(req)]);
  const botIds = new Set(withBot.map((guild) => guild.id));
  const mineIds = new Set(mine.map((guild) => guild.id));

  const visible = owner ? [...withBot, ...mine.filter((guild) => !botIds.has(guild.id))] : mine;

  const guilds = await Promise.all(
    visible.map(async (guild) => ({
      id: guild.id,
      name: guild.name,
      icon: guild.icon,
      botPresent: botIds.has(guild.id),
      managedByMe: mineIds.has(guild.id),
      configured: botIds.has(guild.id) ? (await getGuildSettings(guild.id)) !== null : false,
      inviteUrl: botIds.has(guild.id) ? null : inviteUrl([], guild.id),
    })),
  );

  guilds.sort((a, b) => Number(b.botPresent) - Number(a.botPresent) || a.name.localeCompare(b.name));
  res.json({ guilds, isOwner: owner });
});

// Tout le reste (détails, réglages, XP, contenu, historique, retirer le bot)
guildsRouter.use("/:guildId", requireGuildAccess, guildRouter);
