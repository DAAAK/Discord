import pg from "pg";

import { config } from "../config.js";

/** Base locale (localhost ou socket Unix) : pas de SSL. */
function isLocal(databaseUrl: string): boolean {
  try {
    const url = new URL(databaseUrl);
    const host = url.hostname || url.searchParams.get("host") || "";

    return host === "" || host.startsWith("/") || ["localhost", "127.0.0.1", "[::1]"].includes(host);
  } catch {
    return true;
  }
}

const sslDisabled = /[?&]sslmode=disable\b/.test(config.databaseUrl);

export const pool = new pg.Pool({
  connectionString: config.databaseUrl,
  max: 5,
  // Les bases hébergées (Railway, Neon, Supabase...) exigent SSL, avec un certificat
  // qu'elles signent elles-mêmes. Le bot Python (asyncpg) le négocie tout seul.
  ssl: isLocal(config.databaseUrl) || sslDisabled ? undefined : { rejectUnauthorized: false },
});

// Une connexion inactive coupée par l'hébergeur ne doit pas faire planter l'API.
pool.on("error", (error) => console.error("⚠️ PostgreSQL :", error.message));
