import { Router } from "express";

import { audit } from "../../db/audit.js";
import { botMember, guild as fetchGuild, guildChannels, sendMessage } from "../../discord/bot.js";
import { DiscordError } from "../../discord/rest.js";
import { guildRoles, TEXT_CHANNEL_TYPES } from "./details.js";
import { guildIdOf } from "./params.js";

// Même format que le bot (bot/cogs/roles/views/role_button.py) : il gère les clics.
const customId = (roleId: string) => `rolepanel:${roleId}`;
const BUTTONS_PER_ROW = 5;

/** POST /role-panels { channelId, title, description?, roleIds[] } : publie un panneau de rôles. */
export const panelsRouter = Router({ mergeParams: true });

panelsRouter.post("/", async (req, res) => {
  const guildId = guildIdOf(req);
  const { channelId, title, description, roleIds } = req.body ?? {};

  if (typeof title !== "string" || !title.trim() || title.length > 256) {
    res.status(400).json({ error: "Titre obligatoire (256 caractères max)" });
    return;
  }

  if (!Array.isArray(roleIds) || roleIds.length < 1 || roleIds.length > 25) {
    res.status(400).json({ error: "Entre 1 et 25 rôles" });
    return;
  }

  const [guild, member, channels] = await Promise.all([fetchGuild(guildId), botMember(guildId), guildChannels(guildId)]);
  const roles = guildRoles(guild, member);
  const chosen = roleIds.map((id: unknown) => roles.find((role) => role.id === id));

  if (chosen.some((role) => !role?.assignable)) {
    res.status(400).json({ error: "Un des rôles est introuvable ou au-dessus du rôle du bot" });
    return;
  }

  if (!channels.some((channel) => channel.id === channelId && TEXT_CHANNEL_TYPES.has(channel.type))) {
    res.status(400).json({ error: "Salon invalide" });
    return;
  }

  const buttons = chosen.map((role) => ({ type: 2, style: 2, label: role!.name.slice(0, 80), custom_id: customId(role!.id) }));
  const rows = [];

  for (let i = 0; i < buttons.length; i += BUTTONS_PER_ROW) {
    rows.push({ type: 1, components: buttons.slice(i, i + BUTTONS_PER_ROW) });
  }

  try {
    await sendMessage(channelId, {
      embeds: [{
        title: title.trim(),
        description: (typeof description === "string" && description.trim()) || "Clique sur un bouton pour prendre ou rendre le rôle.",
        color: 0x5865f2,
      }],
      components: rows,
    });
  } catch (error) {
    if (error instanceof DiscordError && error.status === 403) {
      res.status(400).json({ error: "Le bot ne peut pas écrire dans ce salon" });
      return;
    }
    throw error;
  }

  await audit(req, guildId, "role_panel.create", { title, channelId, roles: roleIds });
  res.status(201).json({ ok: true });
});
