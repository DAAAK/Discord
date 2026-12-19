import { Router, type Request } from "express";

import { audit } from "../../db/audit.js";
import {
  countShopItems,
  createShopItem,
  deleteShopItem,
  getEconomyOverview,
  getShopItems,
  ITEM_KINDS,
  MAX_ITEMS,
  updateShopItem,
  type ShopItem,
} from "../../db/economy.js";
import { botMember, guild as fetchGuild } from "../../discord/bot.js";
import { guildRoles } from "./details.js";
import { GACHA } from "./gacha.js";
import { guildIdOf } from "./params.js";

/** Économie : GET /economy (boutique, plus riches, achats), articles de la boutique (POST, PUT, DELETE). */
export const economyRouter = Router({ mergeParams: true });

const isInt = (value: unknown, min: number, max: number) =>
  Number.isInteger(value) && (value as number) >= min && (value as number) <= max;

const BOOSTS = [150, 200, 300]; // ×1,5, ×2, ×3

/** Article propre, ou le texte de la première erreur. Les champs inutiles pour le type sont mis à null. */
async function readItem(req: Request): Promise<Omit<ShopItem, "id"> | string> {
  const { name, description, price, roleId, durationHours, stock, enabled, amount, rarity, emoji } = req.body ?? {};
  const kind = req.body?.kind ?? (roleId ? "role" : "custom");

  if (!ITEM_KINDS.includes(kind)) return "Type d'article inconnu";
  if (typeof name !== "string" || !name.trim() || name.length > 80) return "Nom obligatoire (80 caractères max)";
  if (description != null && (typeof description !== "string" || description.length > 200)) {
    return "Description : 200 caractères max";
  }
  if (!isInt(price, 1, 1_000_000_000)) return "Prix : nombre entier entre 1 et 1 000 000 000";
  if (stock != null && !isInt(stock, 0, 1_000_000)) return "Stock : nombre entier positif (vide = illimité)";

  const item: Omit<ShopItem, "id"> = {
    kind, name: name.trim(), description: typeof description === "string" ? description.trim() : "", price,
    roleId: null, durationHours: null, amount: null, rarity: null, emoji: null, stock: stock ?? null,
    enabled: enabled !== false,
  };

  if (kind === "role") {
    if (durationHours != null && !isInt(durationHours, 1, 8760)) return "Durée : entre 1 et 8 760 heures (un an)";
    // Même règle que les récompenses de niveau : le bot doit pouvoir donner ce rôle
    const guildId = guildIdOf(req);
    const [guild, member] = await Promise.all([fetchGuild(guildId), botMember(guildId)]);
    if (!guildRoles(guild, member).find((role) => role.id === String(roleId ?? ""))?.assignable) {
      return "Rôle introuvable, ou au-dessus du rôle du bot";
    }
    Object.assign(item, { roleId: String(roleId), durationHours: durationHours ?? null });
  } else if (kind === "xp_boost" || kind === "coin_boost") {
    if (!BOOSTS.includes(amount)) return "Boost : ×1,5, ×2 ou ×3";
    if (!isInt(durationHours, 1, 720)) return "Durée du boost : entre 1 et 720 heures (30 jours)";
    Object.assign(item, { amount, durationHours });
  } else if (kind === "xp_pack") {
    if (!isInt(amount, 1, 1_000_000)) return "XP : nombre entier entre 1 et 1 000 000";
    item.amount = amount;
  } else if (kind === "gacha_pack") {
    if (!isInt(amount, 2, 10)) return "Pack : entre 2 et 10 tirages";
    item.amount = amount;
  } else if (kind === "daily_double") {
    if (!isInt(amount, 1, 30)) return "/daily doublés : entre 1 et 30";
    item.amount = amount;
  } else if (kind === "badge") {
    if (typeof emoji !== "string" || !emoji.trim() || emoji.trim().length > 64) return "Badge : un emoji obligatoire";
    item.emoji = emoji.trim();
  } else if (kind === "gacha") {
    if (!GACHA.rarities.some((r: { key: string }) => r.key === rarity)) return "Rareté inconnue";
    item.rarity = rarity;
  }

  return item;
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
