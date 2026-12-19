import { catalog, permissionBits, requiredPermissions } from "../catalog.js";
import { config } from "../config.js";
import type { Guild, Member } from "./types.js";

export const ADMINISTRATOR = 1n << 3n;
export const MANAGE_GUILD = 1n << 5n;

/** Permissions du bot sur le serveur : @everyone + ses rôles (Administrateur = tout). */
export function memberPermissions(guild: Guild, member: Member): bigint {
  const roles = guild.roles.filter((role) => role.id === guild.id || member.roles.includes(role.id));
  const bits = roles.reduce((total, role) => total | BigInt(role.permissions), 0n);

  return bits & ADMINISTRATOR ? ~0n : bits;
}

export type PermissionStatus = "ok" | "missing" | "unneeded";

export interface PermissionLine {
  name: string;
  label: string;
  reason: string;
  status: PermissionStatus;
  /** Modules activés qui en ont besoin */
  neededBy: string[];
}

export function permissionReport(granted: bigint, modules: string[]): PermissionLine[] {
  const needed = new Set(requiredPermissions(modules));

  return Object.entries(catalog.permissions).map(([name, info]) => {
    const has = (granted & BigInt(info.bit)) !== 0n;
    const neededBy = catalog.modules
      .filter((module) => modules.includes(module.key) && module.permissions.includes(name))
      .map((module) => module.label);

    return {
      name,
      label: info.label,
      reason: info.reason,
      status: has ? "ok" : needed.has(name) ? "missing" : "unneeded",
      neededBy: catalog.basePermissions.includes(name) ? ["Général", ...neededBy] : neededBy,
    };
  });
}

/** Lien d'invitation qui demande seulement les permissions utiles aux modules. */
export function inviteUrl(modules: string[], guildId?: string): string {
  const params = new URLSearchParams({
    client_id: config.clientId,
    scope: "bot applications.commands",
    permissions: permissionBits(requiredPermissions(modules)).toString(),
  });

  if (guildId) {
    params.set("guild_id", guildId);
    params.set("disable_guild_select", "true");
  }

  return `https://discord.com/oauth2/authorize?${params}`;
}
