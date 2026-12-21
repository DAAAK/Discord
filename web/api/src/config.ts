import dotenv from "dotenv";

// .env du site, puis celui du bot (DISCORD_TOKEN, DATABASE_URL) : bot/.env
dotenv.config({ path: [".env", "../../bot/.env"], quiet: true });

function required(name: string): string {
  const value = process.env[name];

  if (!value) {
    throw new Error(`La variable d'environnement ${name} est manquante.`);
  }

  return value;
}

export const config = {
  botToken: required("DISCORD_TOKEN"),
  databaseUrl: required("DATABASE_URL"),
  clientId: required("DISCORD_CLIENT_ID"),
  clientSecret: required("DISCORD_CLIENT_SECRET"),
  redirectUri: required("DISCORD_REDIRECT_URI"),
  publicUrl: process.env.PUBLIC_URL ?? "http://localhost:4200",
  sessionSecret: required("SESSION_SECRET"),
  port: Number(process.env.PORT ?? 3000),
  production: process.env.NODE_ENV === "production",
  // API interne du bot (statut, aperçus des cartes, recherche de musiques). Optionnelle.
  botApiUrl: (process.env.BOT_API_URL ?? "").replace(/\/$/, ""),
  botApiToken: process.env.BOT_API_TOKEN ?? "",
  // Envoi automatique des clips Medal (tools/medal-watcher) : « clé:serveur:membre », séparés par des virgules.
  clipUploadKeys: (process.env.CLIP_UPLOAD_KEYS ?? "").split(",").map((entry) => entry.trim().split(":"))
    .filter((parts) => parts.length === 3 && parts[0].length >= 24 && parts.every(Boolean))
    .map(([key, guild, user]) => ({ key, guild, user })),
  extraOwnerIds: (process.env.OWNER_IDS ?? "").split(",").map((id) => id.trim()).filter(Boolean),
};
