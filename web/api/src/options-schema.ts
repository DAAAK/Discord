type Rule =
  | { type: "int"; min: number; max: number }
  | { type: "percent" }
  | { type: "text"; max: number; required?: boolean }
  | { type: "bool" }
  | { type: "ids"; max: number }
  | { type: "texts"; max: number; length: number }
  | { type: "choice"; values: string[] };

/** Paliers de collection par anime (shared/gacha.json « tiers ») : seuil et bonus de chaque palier,
 * réglages tierBronzeCount, tierSilverAffinity… du module gacha. */
export const TIERS = ["Bronze", "Silver", "Gold", "Diamond"];
export const TIER_LIMITS: Record<string, number> = {
  Count: 1000, Affinity: 100, Priority: 60, Royalty: 1_000_000, FusionAnime: 100, FusionJump: 100, ClaimCut: 100,
  Quiz: 100, Coins: 1_000_000, Tickets: 100, Spins: 100,
};

function tierRules(): Record<string, Rule> {
  const rules: Record<string, Rule> = {};
  for (const tier of TIERS) {
    for (const [bonus, max] of Object.entries(TIER_LIMITS)) rules[`tier${tier}${bonus}`] = { type: "int", min: 0, max };
  }
  return rules;
}

/** Réglages modifiables depuis le site, par module. Les valeurs par défaut sont dans shared/modules.json. */
export const OPTION_RULES: Record<string, Record<string, Rule>> = {
  general: {
    language: { type: "choice", values: ["fr", "en"] },
    publicProfiles: { type: "bool" },
  },
  xp: {
    xpPerMessage: { type: "int", min: 0, max: 1000 },
    cooldownSeconds: { type: "int", min: 0, max: 86400 },
    ignoredChannels: { type: "ids", max: 100 },
    levelUpMessage: { type: "text", max: 1000, required: true },
    stackRoles: { type: "bool" },
    gameXpDailyCap: { type: "int", min: 0, max: 10_000_000 },
    hangmanXp: { type: "int", min: 0, max: 100_000 },
    rpsXp: { type: "int", min: 0, max: 100_000 },
    quizXpEasy: { type: "int", min: 0, max: 100_000 },
    quizXpNormal: { type: "int", min: 0, max: 100_000 },
    quizXpHard: { type: "int", min: 0, max: 100_000 },
    emojiXp: { type: "int", min: 0, max: 100_000 },
    anagramXp: { type: "int", min: 0, max: 100_000 },
    spellXp: { type: "int", min: 0, max: 100_000 },
    draftXp: { type: "int", min: 0, max: 100_000 },
    blindtestXp: { type: "int", min: 0, max: 100_000 },
  },
  welcome: {
    joinMessage: { type: "text", max: 1000, required: true },
    leaveMessage: { type: "text", max: 1000, required: true },
    sendImage: { type: "bool" },
    leaveEnabled: { type: "bool" },
    cardJoinMessages: { type: "texts", max: 30, length: 120 },
    cardLeaveMessages: { type: "texts", max: 30, length: 120 },
  },
  // Clips Medal : durée max d'un passage (60 s par défaut) et clips par membre et par jour (0 : sans limite)
  clips: {
    maxSeconds: { type: "int", min: 5, max: 300 },
    dailyLimit: { type: "int", min: 0, max: 100 },
  },
  krosmoz: {
    changeDays: { type: "int", min: 0, max: 365 },
    rubilax: { type: "bool" },
    rubilaxChance: { type: "int", min: 0, max: 100 },
    godIop: { type: "int", min: 0, max: 200 },
    godCra: { type: "int", min: 0, max: 200 },
    godFeca: { type: "int", min: 0, max: 200 },
    godOsamodas: { type: "int", min: 0, max: 90 },
    godEnutrof: { type: "int", min: 0, max: 200 },
    godSram: { type: "int", min: 0, max: 200 },
    godXelor: { type: "int", min: 0, max: 200 },
    godEcaflip: { type: "int", min: 0, max: 100 },
    godEniripsa: { type: "int", min: 0, max: 200 },
    godSadida: { type: "int", min: 0, max: 200 },
    godSacrieur: { type: "int", min: 0, max: 90 },
    godPandawa: { type: "int", min: 0, max: 200 },
  },
  games: {
    draftWeightMythic: { type: "int", min: 0, max: 1000 },
    draftWeightLegendary: { type: "int", min: 0, max: 1000 },
    draftWeightEpic: { type: "int", min: 0, max: 1000 },
    draftWeightRare: { type: "int", min: 0, max: 1000 },
    draftWeightCommon: { type: "int", min: 0, max: 1000 },
  },
  quests: {
    dailyCoins: { type: "int", min: 0, max: 1_000_000 },
    dailyXp: { type: "int", min: 0, max: 100_000 },
    weeklyCoins: { type: "int", min: 0, max: 1_000_000 },
    weeklyXp: { type: "int", min: 0, max: 100_000 },
    bonusCoins: { type: "int", min: 0, max: 1_000_000 },
  },
  gacha: {
    cooldownMinutes: { type: "int", min: 5, max: 1440 },
    rollsPerCooldown: { type: "int", min: 1, max: 50 },
    claimCooldownMinutes: { type: "int", min: 0, max: 10080 },
    claimPrioritySeconds: { type: "int", min: 0, max: 60 },
    takenOwnerCoins: { type: "int", min: 0, max: 1_000_000 },
    takenRollerCoins: { type: "int", min: 0, max: 1_000_000 },
    trioCoins: { type: "int", min: 0, max: 1_000_000 },
    xpCommon: { type: "int", min: 0, max: 100_000 },
    xpRare: { type: "int", min: 0, max: 100_000 },
    xpEpic: { type: "int", min: 0, max: 100_000 },
    xpLegendary: { type: "int", min: 0, max: 100_000 },
    xpMythic: { type: "int", min: 0, max: 100_000 },
    // Chances de chaque rareté (%), 2 décimales max ; les cinq doivent faire 100 (checkTotals)
    chanceMythic: { type: "percent" },
    chanceLegendary: { type: "percent" },
    chanceEpic: { type: "percent" },
    chanceRare: { type: "percent" },
    chanceCommon: { type: "percent" },
    ...tierRules(),
  },
  economy: {
    currencyName: { type: "text", max: 30, required: true },
    currencyEmoji: { type: "text", max: 64, required: true },
    dailyAmount: { type: "int", min: 0, max: 1_000_000 },
    streakBonus: { type: "int", min: 0, max: 1_000_000 },
    streakMax: { type: "int", min: 1, max: 365 },
    hangmanWin: { type: "int", min: 0, max: 1_000_000 },
    rpsWin: { type: "int", min: 0, max: 1_000_000 },
    quizWin: { type: "int", min: 0, max: 1_000_000 },
    quizSpeedBonus: { type: "int", min: 1, max: 5 },
    emojiWin: { type: "int", min: 0, max: 1_000_000 },
    anagramWin: { type: "int", min: 0, max: 1_000_000 },
    spellWin: { type: "int", min: 0, max: 1_000_000 },
    draftWin: { type: "int", min: 0, max: 1_000_000 },
    blindtestPoint: { type: "int", min: 0, max: 1_000_000 },
    levelUpCoins: { type: "int", min: 0, max: 1_000_000 },
    gameDailyCap: { type: "int", min: 0, max: 100_000_000 },
    maxBet: { type: "int", min: 1, max: 1_000_000_000 },
    blackjackBonus: { type: "int", min: 200, max: 500 },
    slotsJackpot: { type: "int", min: 2, max: 1000 },
    slotsPair: { type: "int", min: 100, max: 1000 },
    higherLowerEdge: { type: "int", min: 0, max: 50 },
    gachaSkipPrice: { type: "int", min: 0, max: 1_000_000_000 },
    gachaPremiumPrice: { type: "int", min: 0, max: 1_000_000_000 },
    wheelCoins: { type: "int", min: 0, max: 1_000_000 },
    wheelJackpot: { type: "int", min: 0, max: 100_000_000 },
    chestEveryMinutes: { type: "int", min: 0, max: 1440 },
    chestChannels: { type: "ids", max: 25 },
    chestCoins: { type: "int", min: 0, max: 1_000_000 },
    chestItemChance: { type: "int", min: 0, max: 100 },
  },
};

/** Valeurs propres, ou le texte de la première erreur. Les champs inconnus sont ignorés. */
export function validateOptions(module: string, body: Record<string, unknown>): Record<string, unknown> | string {
  const rules = OPTION_RULES[module];
  const result: Record<string, unknown> = {};

  for (const [name, rule] of Object.entries(rules)) {
    if (!(name in body)) continue;
    const value = body[name];

    if (rule.type === "int") {
      if (!Number.isInteger(value) || (value as number) < rule.min || (value as number) > rule.max) {
        return `${name} : nombre entier entre ${rule.min} et ${rule.max}`;
      }
    } else if (rule.type === "percent") {
      const number = value as number;
      if (typeof value !== "number" || !Number.isFinite(number) || number < 0 || number > 100 || Math.abs(Math.round(number * 100) - number * 100) > 1e-6) {
        return `${name} : pourcentage entre 0 et 100 (2 décimales max)`;
      }
    } else if (rule.type === "text") {
      if (typeof value !== "string" || value.length > rule.max || (rule.required && !value.trim())) {
        return `${name} : texte de ${rule.max} caractères maximum${rule.required ? ", non vide" : ""}`;
      }
    } else if (rule.type === "choice") {
      if (typeof value !== "string" || !rule.values.includes(value)) return `${name} : ${rule.values.join(" ou ")}`;
    } else if (rule.type === "bool") {
      if (typeof value !== "boolean") return `${name} : vrai ou faux`;
    } else if (rule.type === "texts") {
      // Liste de phrases : lignes vides retirées, au moins une phrase
      const lines = Array.isArray(value) ? value.map((line) => (typeof line === "string" ? line.trim() : null)) : [null];
      if (lines.some((line) => line === null || line.length > rule.length)) {
        return `${name} : phrases de ${rule.length} caractères maximum`;
      }
      const kept = lines.filter(Boolean);
      if (!kept.length || kept.length > rule.max) return `${name} : entre 1 et ${rule.max} phrases`;
      result[name] = kept;
      continue;
    } else if (
      !Array.isArray(value) ||
      value.length > rule.max ||
      value.some((id) => typeof id !== "string" || !/^\d{1,20}$/.test(id))
    ) {
      return `${name} : liste d'IDs`;
    }

    result[name] = value;
  }

  return result;
}

const CHANCES = ["chanceMythic", "chanceLegendary", "chanceEpic", "chanceRare", "chanceCommon"];

/** Règles sur plusieurs champs, une fois les valeurs fusionnées avec celles déjà enregistrées. */
export function checkTotals(module: string, options: Record<string, unknown>): string | null {
  if (module !== "gacha") return null;
  const total = CHANCES.reduce((sum, name) => sum + Math.round(Number(options[name] ?? 0) * 100), 0) / 100;
  return total === 100 ? null : `Les chances des raretés doivent faire 100 % au total (actuellement ${total} %)`;
}
