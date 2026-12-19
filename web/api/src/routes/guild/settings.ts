import type { Request, Response } from "express";

import { moduleByKey } from "../../catalog.js";
import { audit } from "../../db/audit.js";
import { saveGuildSettings } from "../../db/settings.js";
import { guildChannels } from "../../discord/bot.js";
import { TEXT_CHANNEL_TYPES } from "./details.js";

/** PUT { modules: string[], channels: { [module]: channelId } } */
export async function updateSettings(req: Request, res: Response): Promise<void> {
  const guildId = String(req.params.guildId);
  const { modules, channels } = req.body ?? {};

  if (!Array.isArray(modules) || modules.some((key) => !moduleByKey.has(key))) {
    res.status(400).json({ error: "Liste de modules invalide" });
    return;
  }

  const textChannels = new Set(
    (await guildChannels(guildId))
      .filter((channel) => TEXT_CHANNEL_TYPES.has(channel.type))
      .map((channel) => channel.id),
  );
  const cleaned: Record<string, string> = {};

  for (const [key, channelId] of Object.entries(channels ?? {})) {
    // Un salon seulement pour un module activé qui en utilise un, et qui existe sur ce serveur.
    if (!modules.includes(key) || !moduleByKey.get(key)?.channel || !channelId) continue;

    if (typeof channelId !== "string" || !textChannels.has(channelId)) {
      res.status(400).json({ error: `Salon invalide pour le module ${key}` });
      return;
    }

    cleaned[key] = channelId;
  }

  // Garde l'ordre du catalogue, comme le /setup du bot.
  const ordered = [...moduleByKey.keys()].filter((key) => modules.includes(key));

  await saveGuildSettings(guildId, { modules: ordered, channels: cleaned });
  await audit(req, guildId, "settings.update", { modules: ordered, channels: cleaned });
  res.json({ modules: ordered, channels: cleaned });
}
