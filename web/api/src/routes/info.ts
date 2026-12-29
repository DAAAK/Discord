import { Router } from "express";

import { isMemberOf, requireLogin } from "../access.js";
import { BotUnavailable, botJson } from "../bot-api.js";
import { economyCurrency, getEconomyOverview, getShopItems } from "../db/economy.js";
import { getGachaCollectors, getGachaTrioRanking, getGachaValueRanking } from "../db/gacha.js";
import { TIER_LIST, getAnimeLeaders, tierKey } from "../db/gacha-tiers.js";
import { getModuleOptions } from "../db/options.js";
import { getGuildSettings } from "../db/settings.js";
import { getLevelRoles } from "../db/xp.js";
import { guild } from "../discord/bot.js";
import { TIER_LIMITS } from "../options-schema.js";
import { GACHA, raritiesWithChances } from "./guild/gacha.js";

/**
 * « Infos du serveur » pour ses membres, en lecture seule : ce que les admins règlent et que les membres
 * doivent connaître (raretés et classements du gacha, boutique et plus riches, récompenses de niveau, bonus des dieux,
 * quêtes du jour et de la semaine avec l'avancée du membre connecté).
 * Une section vaut null quand son module est désactivé.
 */
export const infoRouter = Router();

const TIER_BONUSES = Object.keys(TIER_LIMITS);

infoRouter.use(requireLogin);

const XP_KEYS: Record<string, string> = { common: "xpCommon", rare: "xpRare", epic: "xpEpic", legendary: "xpLegendary", mythic: "xpMythic" };
const POINTS: Record<string, number> = Object.fromEntries(
  (GACHA.rarities as { key: string; points?: number }[]).map((r) => [r.key, r.points ?? 1]),
);

/** GET /api/info/:guildId */
infoRouter.get("/:guildId", async (req, res) => {
  const guildId = String(req.params.guildId);
  if (!/^\d{1,20}$/.test(guildId) || !(await isMemberOf(req, guildId))) {
    res.status(403).json({ error: "Réservé aux membres de ce serveur" });
    return;
  }

  const [server, settings] = await Promise.all([guild(guildId), getGuildSettings(guildId)]);
  const modules = settings?.modules ?? null;
  const on = (module: string) => !modules || modules.includes(module);

  const [gacha, shop, levels, gods, quests] = await Promise.all([
    on("gacha") ? gachaInfo(guildId) : null,
    on("economy") ? shopInfo(guildId, modules) : null,
    on("xp") && on("roles") ? getLevelRoles(guildId) : null,
    on("krosmoz") ? godsInfo(guildId) : null,
    on("quests") ? questsInfo(guildId, req.session.user!.id) : null,
  ]);
  const roles = new Map(server.roles.map((role) => [role.id, role]));

  res.json({
    guild: { id: guildId, name: server.name, icon: server.icon ? `https://cdn.discordapp.com/icons/${guildId}/${server.icon}.png?size=128` : null },
    gacha,
    shop,
    levelRoles: levels
      ?.filter((reward) => roles.has(reward.roleId))
      .map((reward) => {
        const role = roles.get(reward.roleId)!;
        return { level: reward.level, name: role.name, color: role.color ? `#${role.color.toString(16).padStart(6, "0")}` : null };
      }) ?? null,
    gods,
    quests,
  });
});

/** Quêtes du jour et de la semaine (le bot les tire) ; { unavailable: true } si le bot ne répond pas. */
async function questsInfo(guildId: string, userId: string) {
  try {
    const { status, body } = await botJson<{ enabled: boolean }>("/quests", { guild: guildId, user: userId });
    return status === 200 && body.enabled ? body : null;
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    return { unavailable: true };
  }
}

async function gachaInfo(guildId: string) {
  const options = await getModuleOptions(guildId, "gacha");
  const [collectors, value, trios, animeLeaders] = await Promise.all([
    getGachaCollectors(guildId),
    getGachaValueRanking(guildId, POINTS),
    getGachaTrioRanking(guildId),
    getAnimeLeaders(guildId, options),
  ]);
  const rarities = raritiesWithChances(options).map((r) => ({ ...r, xp: Number(options[XP_KEYS[r.key]] ?? 0) }));
  const rules = {
    rollsPerCooldown: Number(options.rollsPerCooldown),
    cooldownMinutes: Number(options.cooldownMinutes),
    claimCooldownMinutes: Number(options.claimCooldownMinutes),
  };
  // Paliers de collection par anime : seuil et bonus réglés pour ce serveur (seuil 0 : palier désactivé)
  const tiers = TIER_LIST.map((tier) => ({
    ...tier,
    values: Object.fromEntries(TIER_BONUSES.map((bonus) => [bonus, Number(options[tierKey(tier, bonus)] ?? 0)])),
  })).filter((tier) => tier.values.Count > 0);
  return { rules, rarities, collectors, value, trios, tiers, animeLeaders };
}

async function shopInfo(guildId: string, modules: string[] | null) {
  const [options, items, overview] = await Promise.all([
    getModuleOptions(guildId, "economy"),
    getShopItems(guildId),
    getEconomyOverview(guildId),
  ]);
  return {
    currency: economyCurrency(modules, options),
    richest: overview.richest,
    coins: overview.coins,
    holders: overview.holders,
    items: items
      .filter((item) => item.enabled && item.stock !== 0)
      .map(({ id, kind, name, description, price, stock, emoji }) => ({ id, kind, name, description, price, stock, emoji })),
  };
}

async function godsInfo(guildId: string) {
  const options = await getModuleOptions(guildId, "krosmoz");
  return Object.fromEntries(Object.entries(options).filter(([key, value]) => key.startsWith("god") && typeof value === "number"));
}
