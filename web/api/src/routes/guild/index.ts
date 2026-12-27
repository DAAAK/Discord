import { Router } from "express";

import { audit, getAudit } from "../../db/audit.js";
import { leaveGuild } from "../../discord/bot.js";
import { contentRouter } from "./content.js";
import { draftRouter } from "./draft.js";
import { economyRouter } from "./economy.js";
import { gachaOverview } from "./gacha.js";
import { guildDetails } from "./details.js";
import { optionsRouter } from "./options.js";
import { panelsRouter } from "./panels.js";
import { playlistsRouter, searchMusic } from "./playlists.js";
import { previewsRouter } from "./previews.js";
import { resetsRouter } from "./resets.js";
import { updateSettings } from "./settings.js";
import { serverStats } from "./stats.js";
import { xpRouter } from "./xp.js";
import { guildIdOf } from "./params.js";

/** Tout ce qui concerne un serveur : /api/guilds/:guildId/... (accès déjà vérifié). */
export const guildRouter = Router({ mergeParams: true });

guildRouter.get("/", guildDetails);
guildRouter.put("/settings", updateSettings);

guildRouter.use("/options", optionsRouter);
guildRouter.use("/content", contentRouter);
guildRouter.use("/role-panels", panelsRouter);
guildRouter.use("/playlists", playlistsRouter);
guildRouter.get("/music/search", searchMusic);
guildRouter.use("/preview", previewsRouter);
guildRouter.get("/gacha", gachaOverview);
guildRouter.use("/draft", draftRouter);
guildRouter.use("/economy", economyRouter);
guildRouter.use("/resets", resetsRouter);
guildRouter.get("/stats", serverStats);
guildRouter.use("/", xpRouter);

guildRouter.get("/audit", async (req, res) => {
  res.json(await getAudit(guildIdOf(req), 100));
});

// Retirer le bot du serveur
guildRouter.delete("/bot", async (req, res) => {
  const guildId = guildIdOf(req);

  await audit(req, guildId, "bot.leave");
  await leaveGuild(guildId);
  res.status(204).end();
});
