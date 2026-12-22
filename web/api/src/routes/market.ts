import { Router, type Request, type Response } from "express";

import { isMemberOf, requireLogin } from "../access.js";
import { BotUnavailable, botJson, botPost } from "../bot-api.js";
import { economyCurrency, getBalances } from "../db/economy.js";
import { getMarket, getSellableCards } from "../db/gacha-market.js";
import { getModuleOptions } from "../db/options.js";
import { getGuildSettings } from "../db/settings.js";
import { guild } from "../discord/bot.js";
import { guildMembers, memberName } from "../discord/members.js";
import { GACHA } from "./guild/gacha.js";

/** Marché gacha pour les membres connectés : voir les ventes, vendre, retirer, acheter (le bot fait les échanges). */
export const marketRouter = Router();

marketRouter.use(requireLogin);

async function member(req: Request, res: Response): Promise<string | null> {
  const guildId = String(req.params.guildId);
  if (!/^\d{1,20}$/.test(guildId) || !(await isMemberOf(req, guildId))) {
    res.status(403).json({ error: "Réservé aux membres de ce serveur" });
    return null;
  }
  return guildId;
}

/** GET /api/market/:guildId : ventes (avec le nom des vendeurs), mes persos à vendre, mon solde. */
marketRouter.get("/:guildId", async (req, res) => {
  const guildId = await member(req, res);
  if (!guildId) return;
  const me = req.session.user!.id;

  const [server, sales, cards, members, balances, settings, economy] = await Promise.all([
    guild(guildId),
    getMarket(guildId),
    getSellableCards(guildId, me),
    guildMembers(guildId),
    getBalances(guildId),
    getGuildSettings(guildId),
    getModuleOptions(guildId, "economy"),
  ]);
  const modules = settings?.modules ?? null;
  const names = new Map(members.map((m) => [m.user.id, memberName(m)]));

  res.json({
    guild: { id: guildId, name: server.name, icon: server.icon ? `https://cdn.discordapp.com/icons/${guildId}/${server.icon}.png?size=128` : null },
    rarities: GACHA.rarities,
    enabled: !modules || modules.includes("gacha"),
    currency: economyCurrency(modules, economy),
    balance: balances.get(me) ?? 0,
    sales: sales.map((sale) => ({ ...sale, sellerName: names.get(sale.sellerId) ?? null, mine: sale.sellerId === me })),
    cards,
  });
});

type BestCard = { rank: number; id: number; name: string; anime: string | null; image: string | null; url: string | null; rarity: string; owner: string | null };

/** GET /api/market/:guildId/best?page=N : les meilleures cartes du gacha (comme /meilleures-cartes), avec leur propriétaire. */
marketRouter.get("/:guildId/best", async (req, res) => {
  const guildId = await member(req, res);
  if (!guildId) return;
  const page = Number(req.query.page ?? 0);
  if (!Number.isInteger(page) || page < 0) {
    res.status(400).json({ error: "Page invalide" });
    return;
  }

  try {
    const [{ status, body }, members, server] = await Promise.all([
      botJson<{ page: number; lastPage: number; cards: BestCard[] }>("/gacha/best", { guild: guildId, page: String(page) }, 20_000),
      guildMembers(guildId),
      guild(guildId),
    ]);
    if (status !== 200) {
      res.status(status).json(body);
      return;
    }
    const names = new Map(members.map((m) => [m.user.id, memberName(m)]));
    res.json({
      ...body,
      guild: { id: guildId, name: server.name },
      rarities: GACHA.rarities,
      cards: body.cards.map((card) => ({ ...card, mine: card.owner === req.session.user!.id, ownerName: card.owner ? (names.get(card.owner) ?? null) : null })),
    });
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: "Le bot ne répond pas, réessaie dans un instant" });
  }
});

/** POST /api/market/:guildId/{sell,cancel,buy} {character, price?} → le bot (annonces sur Discord comprises). */
for (const action of ["sell", "cancel", "buy"] as const) {
  marketRouter.post(`/:guildId/${action}`, async (req, res) => {
    const guildId = await member(req, res);
    if (!guildId) return;
    const character = Number(req.body?.character);
    const price = Number(req.body?.price ?? 0);
    if (!Number.isInteger(character) || character <= 0 || !Number.isInteger(price) || price < 0) {
      res.status(400).json({ error: "Perso ou prix invalide" });
      return;
    }

    try {
      const { status, body } = await botPost(`/gacha/${action}`, { guild: guildId, user: req.session.user!.id, character, price });
      res.status(status).json(body);
    } catch (error) {
      if (!(error instanceof BotUnavailable)) throw error;
      res.status(503).json({ error: "Le bot ne répond pas, réessaie dans un instant" });
    }
  });
}
