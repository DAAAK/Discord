import connectPgSimple from "connect-pg-simple";
import session from "express-session";

import { config } from "./config.js";
import { pool } from "./db/pool.js";
import type { DiscordUser } from "./discord/types.js";

declare module "express-session" {
  interface SessionData {
    oauthState?: string;
    accessToken?: string;
    user?: DiscordUser;
  }
}

const PgStore = connectPgSimple(session);

// Sessions stockées dans PostgreSQL (table "session", créée automatiquement).
export const sessionMiddleware = session({
  store: new PgStore({ pool, createTableIfMissing: true }),
  secret: config.sessionSecret,
  resave: false,
  saveUninitialized: false,
  cookie: {
    httpOnly: true,
    sameSite: "lax",
    secure: config.production,
    maxAge: 7 * 24 * 3600 * 1000,
  },
});
