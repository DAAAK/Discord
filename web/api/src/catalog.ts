import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

// Même catalogue que le bot Python : shared/modules.json à la racine du repo.
const path = fileURLToPath(new URL("../../../shared/modules.json", import.meta.url));

export interface PermissionInfo {
  label: string;
  reason: string;
  bit: string;
}

export interface ModuleInfo {
  key: string;
  label: string;
  emoji: string;
  description: string;
  cogs: string[];
  permissions: string[];
  channel: string | null;
}

export interface Catalog {
  permissions: Record<string, PermissionInfo>;
  basePermissions: string[];
  coreCogs: string[];
  modules: ModuleInfo[];
  /** Réglages par défaut de chaque module (xp, welcome...) */
  options: Record<string, Record<string, unknown>>;
  placeholders: Record<string, string>;
  /** Langues proposées aux serveurs : code -> nom */
  languages: Record<string, string>;
  /** Textes traduits : langue -> libellés des modules et réglages par défaut */
  localized: Record<string, { modules: Record<string, { label: string; description: string }>; options: Record<string, Record<string, unknown>> }>;
}

export const catalog: Catalog = JSON.parse(readFileSync(path, "utf-8"));

export const moduleByKey = new Map(catalog.modules.map((module) => [module.key, module]));

/** Permissions de base + celles des modules choisis, sans doublon. */
export function requiredPermissions(moduleKeys: string[]): string[] {
  const names = new Set(catalog.basePermissions);

  for (const key of moduleKeys) {
    moduleByKey.get(key)?.permissions.forEach((name) => names.add(name));
  }

  return [...names];
}

export function permissionBits(names: string[]): bigint {
  return names.reduce((bits, name) => bits | BigInt(catalog.permissions[name].bit), 0n);
}

/** Réglages par défaut d'un module dans une langue (le français sert de base). */
export function defaultOptions(module: string, language: string): Record<string, unknown> {
  return { ...catalog.options[module], ...catalog.localized[language]?.options[module] };
}
