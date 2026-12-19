import type { Request } from "express";

/** ID du serveur de l'URL (/api/guilds/:guildId/...), hérité par les sous-routes. */
export const guildIdOf = (req: Request): string => String((req.params as Record<string, string>).guildId);
