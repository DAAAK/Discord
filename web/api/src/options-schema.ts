type Rule =
  | { type: "int"; min: number; max: number }
  | { type: "text"; max: number; required?: boolean }
  | { type: "bool" }
  | { type: "ids"; max: number };

/** Réglages modifiables depuis le site, par module. Les valeurs par défaut sont dans shared/modules.json. */
export const OPTION_RULES: Record<string, Record<string, Rule>> = {
  xp: {
    xpPerMessage: { type: "int", min: 0, max: 1000 },
    cooldownSeconds: { type: "int", min: 0, max: 86400 },
    ignoredChannels: { type: "ids", max: 100 },
    levelUpMessage: { type: "text", max: 1000, required: true },
    stackRoles: { type: "bool" },
  },
  welcome: {
    joinMessage: { type: "text", max: 1000, required: true },
    leaveMessage: { type: "text", max: 1000, required: true },
    sendImage: { type: "bool" },
    leaveEnabled: { type: "bool" },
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
    } else if (rule.type === "text") {
      if (typeof value !== "string" || value.length > rule.max || (rule.required && !value.trim())) {
        return `${name} : texte de ${rule.max} caractères maximum${rule.required ? ", non vide" : ""}`;
      }
    } else if (rule.type === "bool") {
      if (typeof value !== "boolean") return `${name} : vrai ou faux`;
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
