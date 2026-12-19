import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { Router } from "express";

import { requireLogin } from "../access.js";
import { catalog } from "../catalog.js";
import { pool } from "../db/pool.js";

/** GET /api/commands : les slash commands du bot, écrites en base par le bot à chaque démarrage. */
export const commandsRouter = Router();

// Descriptions anglaises (clé = texte français), partagées avec le bot
const english: Record<string, string> = JSON.parse(
  readFileSync(fileURLToPath(new URL("../../../../shared/commands.en.json", import.meta.url)), "utf-8"),
);

const moduleOrder = new Map(catalog.modules.map((module, index) => [module.key, index]));

commandsRouter.get("/", requireLogin, async (_req, res) => {
  const { rows } = await pool.query<{ name: string; description: string; module: string | null; staff: boolean }>(
    `SELECT Name AS name, Description AS description, Module AS module, StaffOnly AS staff FROM BotCommands`,
  );

  // Ordre des modules du catalogue (commandes hors module en premier), puis par nom
  const rank = (module: string | null) => (module === null ? -1 : (moduleOrder.get(module) ?? 999));
  rows.sort((a, b) => rank(a.module) - rank(b.module) || a.name.localeCompare(b.name));

  res.json(rows.map((row) => ({ ...row, descriptionEn: english[row.description] ?? null })));
});
