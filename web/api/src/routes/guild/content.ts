import { type Request, type Response, Router } from "express";

import { CONTENT_KINDS } from "../../content-kinds.js";
import { audit } from "../../db/audit.js";
import { type ContentKind, createContent, deleteContent, listContent, updateContent } from "../../db/content.js";
import { guildIdOf } from "./params.js";

/** GIFs, webtoons, streamers, menu d'aide : /content/:kind et /content/:kind/:key */
export const contentRouter = Router({ mergeParams: true });

function kindOf(req: Request, res: Response): ContentKind | null {
  const kind = CONTENT_KINDS[String(req.params.kind)];

  if (!kind) res.status(404).json({ error: "Type de contenu inconnu" });
  return kind ?? null;
}

contentRouter.get("/:kind", async (req, res) => {
  const kind = kindOf(req, res);
  if (kind) res.json(await listContent(kind, guildIdOf(req)));
});

contentRouter.post("/:kind", async (req, res) => {
  const kind = kindOf(req, res);
  if (!kind) return;

  const values = kind.validate(req.body ?? {}, false);
  if (typeof values === "string") {
    res.status(400).json({ error: values });
    return;
  }

  const guildId = guildIdOf(req);

  if (!(await createContent(kind, guildId, values))) {
    res.status(409).json({ error: "Existe déjà" });
    return;
  }

  await audit(req, guildId, `${req.params.kind}.create`, values);
  res.status(201).json(values);
});

contentRouter.put("/:kind/:key", async (req, res) => {
  const kind = kindOf(req, res);
  if (!kind) return;

  const values = kind.validate(req.body ?? {}, true);
  if (typeof values === "string") {
    res.status(400).json({ error: values });
    return;
  }

  const { guildId, key } = req.params as Record<string, string>;
  delete values[kind.key.name]; // la clé ne se modifie pas

  if (!(await updateContent(kind, guildId, key, values))) {
    res.status(404).json({ error: "Introuvable" });
    return;
  }

  await audit(req, guildId, `${req.params.kind}.update`, { [kind.key.name]: key, ...values });
  res.json({ [kind.key.name]: key, ...values });
});

contentRouter.delete("/:kind/:key", async (req, res) => {
  const kind = kindOf(req, res);
  if (!kind) return;

  const { guildId, key } = req.params as Record<string, string>;

  if (!(await deleteContent(kind, guildId, key))) {
    res.status(404).json({ error: "Introuvable" });
    return;
  }

  await audit(req, guildId, `${req.params.kind}.delete`, { [kind.key.name]: key });
  res.status(204).end();
});
