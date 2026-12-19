import { Router, type Request } from "express";

import { audit } from "../../db/audit.js";
import {
  countShopItems,
  createShopItem,
  deleteShopItem,
  getEconomyOverview,
  getShopItems,
  MAX_ITEMS,
  updateShopItem,
  type ShopItem,
} from "../../db/economy.js";
import { botMember, guild as fetchGuild } from "../../discord/bot.js";
import { guildRoles } from "./details.js";
import { guildIdOf } from "./params.js";

/** Économie : GET /economy (boutique, plus riches, achats), articles de la boutique (POST, PUT, DELETE). */
export const economyRouter = Router({ mergeParams: true });

const isInt = (value: unknown, min: number, max: number) =>
  Number.isInteger(value) && (value as number) >= min && (value as number) <= max;

/** Article propre, ou le texte de la première erreur. */
async function readItem(req: Request): Promise<Omit<ShopItem, "id"> | string> {
  const { name, description, price, roleId, durationHours, stock, enabled } = req.body ?? {};

  if (typeof name !== "string" || !name.trim() || name.length > 80) return "Nom obligatoire (80 caractères max)";
  if (description != null && (typeof description !== "string" || description.length > 200)) {
    return "Description : 200 caractères max";
  }
  if (!isInt(price, 1, 1_000_000_000)) return "Prix : nombre entier entre 1 et 1 000 000 000";
  if (durationHours != null && !isInt(durationHours, 1, 8760)) return "Durée : entre 1 et 8 760 heures (un an)";
  if (stock != null && !isInt(stock, 0, 1_000_000)) return "Stock : nombre entier positif (vide = illimité)";
  if (durationHours != null && !roleId) return "Une durée ne sert que pour un rôle";

  if (roleId != null && roleId !== "") {
    // Même règle que les récompenses de niveau : le bot doit pouvoir donner ce rôle
    const guildId = guildIdOf(req);
    const [guild, member] = await Promise.all([fetchGuild(guildId), botMember(guildId)]);
    if (!guildRoles(guild, member).find((role) => role.id === roleId)?.assignable) {
      return "Rôle introuvable, ou au-dessus du rôle du bot";
    }
  }

  return {
    name: name.trim(),
    description: typeof description === "string" ? description.trim() : "",
    price,
    roleId: roleId ? String(roleId) : null,
    durationHours: durationHours ?? null,
    stock: stock ?? null,
    enabled: enabled !== false,
  };
}

economyRouter.get("/", async (req, res) => {
  const guildId = guildIdOf(req);
  const [items, overview] = await Promise.all([getShopItems(guildId), getEconomyOverview(guildId)]);
  res.json({ items, maxItems: MAX_ITEMS, ...overview });
});

economyRouter.post("/items", async (req, res) => {
  const guildId = guildIdOf(req);
  const item = await readItem(req);

  if (typeof item === "string") {
    res.status(400).json({ error: item });
    return;
  }
  if ((await countShopItems(guildId)) >= MAX_ITEMS) {
    res.status(400).json({ error: `${MAX_ITEMS} articles au maximum` });
    return;
  }

  const created = await createShopItem(guildId, item);
  await audit(req, guildId, "shop.create", { name: item.name, price: item.price });
  res.status(201).json(created);
});

economyRouter.put("/items/:itemId", async (req, res) => {
  const guildId = guildIdOf(req);
  const id = Number(req.params.itemId);
  const item = await readItem(req);

  if (typeof item === "string") {
    res.status(400).json({ error: item });
    return;
  }

  const updated = Number.isInteger(id) ? await updateShopItem(guildId, id, item) : null;
  if (!updated) {
    res.status(404).json({ error: "Article introuvable" });
    return;
  }

  await audit(req, guildId, "shop.update", { name: item.name, price: item.price });
  res.json(updated);
});

economyRouter.delete("/items/:itemId", async (req, res) => {
  const guildId = guildIdOf(req);
  const id = Number(req.params.itemId);

  if (!Number.isInteger(id) || !(await deleteShopItem(guildId, id))) {
    res.status(404).json({ error: "Article introuvable" });
    return;
  }

  await audit(req, guildId, "shop.delete", { id });
  res.status(204).end();
});
