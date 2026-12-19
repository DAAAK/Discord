import type { NextFunction, Request, Response } from "express";

import { botGuilds, ownerIds } from "./discord/bot.js";
import { fetchUserGuilds } from "./discord/oauth.js";
import { ADMINISTRATOR, MANAGE_GUILD } from "./discord/permissions.js";
import { cached } from "./discord/rest.js";
import type { PartialGuild } from "./discord/types.js";

export function requireLogin(req: Request, res: Response, next: NextFunction): void {
  if (!req.session.user || !req.session.accessToken) {
    res.status(401).json({ error: "Non connecté" });
    return;
  }

  next();
}

export async function isOwner(req: Request): Promise<boolean> {
  return (await ownerIds()).has(req.session.user!.id);
}

/** Serveurs où l'utilisateur a « Gérer le serveur » (ou Administrateur, ou propriétaire). */
export async function managedGuilds(req: Request): Promise<PartialGuild[]> {
  const { user, accessToken } = req.session;
  const guilds = await cached(`user:${user!.id}:guilds`, 60, () => fetchUserGuilds(accessToken!));

  return guilds.filter((guild) => {
    const bits = BigInt(guild.permissions ?? "0");
    return guild.owner || (bits & ADMINISTRATOR) !== 0n || (bits & MANAGE_GUILD) !== 0n;
  });
}

/** Serveurs dont la personne connectée est membre et où le bot est installé. */
export async function memberGuilds(req: Request): Promise<PartialGuild[]> {
  const { user, accessToken } = req.session;
  if (!user || !accessToken) return [];

  const [mine, withBot] = await Promise.all([
    cached(`user:${user.id}:guilds`, 60, () => fetchUserGuilds(accessToken)),
    botGuilds(),
  ]);
  const botIds = new Set(withBot.map((guild) => guild.id));
  return mine.filter((guild) => botIds.has(guild.id));
}

/** La personne connectée est-elle membre de ce serveur (ou propriétaire du bot) ? */
export async function isMemberOf(req: Request, guildId: string): Promise<boolean> {
  if (!req.session.user || !req.session.accessToken) return false;
  return (await isOwner(req)) || (await memberGuilds(req)).some((guild) => guild.id === guildId);
}

/** 404 si le bot n'y est pas, 403 si l'utilisateur ne peut pas gérer ce serveur. */
export async function requireGuildAccess(req: Request, res: Response, next: NextFunction): Promise<void> {
  const guildId = String(req.params.guildId);
  const botIn = (await botGuilds()).some((guild) => guild.id === guildId);

  if (!botIn) {
    res.status(404).json({ error: "Le bot n'est pas sur ce serveur" });
    return;
  }

  const allowed = (await isOwner(req)) || (await managedGuilds(req)).some((guild) => guild.id === guildId);

  if (!allowed) {
    res.status(403).json({ error: "Tu ne peux pas gérer ce serveur" });
    return;
  }

  next();
}
