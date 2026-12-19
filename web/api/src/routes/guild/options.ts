import { Router } from "express";

import { audit } from "../../db/audit.js";
import { getModuleOptions, saveModuleOptions } from "../../db/options.js";
import { OPTION_RULES, validateOptions } from "../../options-schema.js";

/** Réglages d'un module (xp, welcome) : GET / PUT /options/:module */
export const optionsRouter = Router({ mergeParams: true });

optionsRouter.get("/:module", async (req, res) => {
  const { guildId, module } = req.params as Record<string, string>;

  if (!OPTION_RULES[module]) {
    res.status(404).json({ error: "Module sans réglages" });
    return;
  }

  res.json(await getModuleOptions(guildId, module));
});

optionsRouter.put("/:module", async (req, res) => {
  const { guildId, module } = req.params as Record<string, string>;

  if (!OPTION_RULES[module]) {
    res.status(404).json({ error: "Module sans réglages" });
    return;
  }

  const values = validateOptions(module, req.body ?? {});

  if (typeof values === "string") {
    res.status(400).json({ error: values });
    return;
  }

  // On repart des réglages actuels : un champ absent garde sa valeur.
  const merged = { ...(await getModuleOptions(guildId, module)), ...values };

  await saveModuleOptions(guildId, module, merged);
  await audit(req, guildId, `options.${module}`, values);

  res.json(merged);
});
