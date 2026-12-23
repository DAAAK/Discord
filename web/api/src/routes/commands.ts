import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { Router } from "express";

import { requireLogin } from "../access.js";
import { catalog } from "../catalog.js";
import { pool } from "../db/pool.js";

/** GET /api/commands : les slash commands du bot, écrites en base par le bot à chaque démarrage. */
export const commandsRouter = Router();

type Entry = [string, string];
interface CommandsFile {
  groups: Record<string, { fr: Entry; en: Entry }>;
  commands: Record<string, { group?: string; fr: Entry; en: Entry }>;
}

// Noms et descriptions en français et en anglais, partagés avec le bot (clé = nom dans le code)
const file: CommandsFile = JSON.parse(
  readFileSync(fileURLToPath(new URL("../../../../shared/commands.json", import.meta.url)), "utf-8"),
);

/** « pieces ajouter » pour add-coins en français ; null si la commande n'est pas dans le fichier. */
function localized(key: string, language: "fr" | "en"): { name: string; description: string } | null {
  const command = file.commands[key];
  if (!command) return null;
  const [name, description] = command[language];
  const group = command.group ? file.groups[command.group]?.[language][0] : undefined;
  return { name: group ? `${group} ${name}` : name, description };
}

const moduleOrder = new Map(catalog.modules.map((module, index) => [module.key, index]));

commandsRouter.get("/", requireLogin, async (_req, res) => {
  const { rows } = await pool.query<{ name: string; description: string; module: string | null; staff: boolean }>(
    `SELECT Name AS name, Description AS description, Module AS module, StaffOnly AS staff FROM BotCommands`,
  );

  const list = rows.map((row) => {
    const fr = localized(row.name, "fr");
    const en = localized(row.name, "en");
    return {
      name: fr?.name ?? row.name,
      description: fr?.description ?? row.description,
      nameEn: en?.name ?? row.name,
      descriptionEn: en?.description ?? null,
      module: row.module,
      staff: row.staff,
    };
  });

  // Ordre des modules du catalogue (commandes hors module en premier), puis par nom
  const rank = (module: string | null) => (module === null ? -1 : (moduleOrder.get(module) ?? 999));
  list.sort((a, b) => rank(a.module) - rank(b.module) || a.name.localeCompare(b.name));

  res.json(list);
});
