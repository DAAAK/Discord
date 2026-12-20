import type { Request, Response } from "express";

import { catalog } from "../../catalog.js";
import { getGuildSettings } from "../../db/settings.js";
import { botMember, guild as fetchGuild, guildChannels } from "../../discord/bot.js";
import { inviteUrl, memberPermissions, permissionReport } from "../../discord/permissions.js";
import type { Guild, Member } from "../../discord/types.js";

export const TEXT_CHANNEL_TYPES = new Set([0, 5]); // salon textuel, salon d'annonces
const CATEGORY = 4;

/** Rôles du serveur ; `assignable` : le bot peut le donner (sous son rôle le plus haut, pas géré). */
export function guildRoles(guild: Guild, member: Member) {
  const botTop = Math.max(0, ...guild.roles.filter((r) => member.roles.includes(r.id)).map((r) => r.position));

  return guild.roles
    .filter((role) => role.id !== guild.id)
    .sort((a, b) => b.position - a.position)
    .map((role) => ({
      id: role.id,
      name: role.name,
      color: role.color,
      assignable: !role.managed && role.position < botTop,
    }));
}

export async function guildDetails(req: Request, res: Response): Promise<void> {
  const guildId = String(req.params.guildId);
  const [guild, channels, member, settings] = await Promise.all([
    fetchGuild(guildId),
    guildChannels(guildId),
    botMember(guildId),
    getGuildSettings(guildId),
  ]);

  const modules = settings?.modules ?? [];
  const granted = memberPermissions(guild, member);
  const categories = channels.filter((c) => c.type === CATEGORY);
  const categoryName = new Map(categories.map((c) => [c.id, c.name]));

  res.json({
    guild: {
      id: guild.id,
      name: guild.name,
      icon: guild.icon,
      memberCount: guild.approximate_member_count ?? null,
    },
    // null : jamais configuré, tous les modules sont actifs (comportement du bot)
    settings,
    channels: channels
      .filter((channel) => TEXT_CHANNEL_TYPES.has(channel.type))
      .sort((a, b) => a.position - b.position)
      .map((channel) => ({
        id: channel.id,
        name: channel.name,
        category: channel.parent_id ? categoryName.get(channel.parent_id) ?? null : null,
      })),
    categories: [...categories].sort((a, b) => a.position - b.position).map((c) => ({ id: c.id, name: c.name })),
    roles: guildRoles(guild, member),
    permissions: permissionReport(granted, settings ? modules : catalog.modules.map((m) => m.key)),
    fixPermissionsUrl: inviteUrl(modules, guildId),
    // Remises à zéro : réservées au propriétaire du serveur
    isGuildOwner: guild.owner_id === req.session.user?.id,
  });
}
