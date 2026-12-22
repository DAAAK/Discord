import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

import express, { type NextFunction, type Request, type Response } from "express";

import { catalog } from "./catalog.js";
import { DiscordError } from "./discord/rest.js";
import { authRouter } from "./routes/auth.js";
import { clipsRouter } from "./routes/clips.js";
import { commandsRouter } from "./routes/commands.js";
import { guildsRouter } from "./routes/guilds.js";
import { infoRouter } from "./routes/info.js";
import { marketRouter } from "./routes/market.js";
import { membersRouter } from "./routes/members.js";
import { ownerRouter } from "./routes/owner.js";
import { publicRouter } from "./routes/public.js";
import { statusRouter } from "./routes/status.js";
import { sessionMiddleware } from "./session.js";
import { serveSite } from "./site.js";

export const app = express();

app.set("trust proxy", 1);
app.use(express.json());
app.use(sessionMiddleware);

app.use("/api/auth", authRouter);
app.use("/api/guilds", guildsRouter);
app.use("/api/commands", commandsRouter);
app.use("/api/owner", ownerRouter);
app.use("/api/status", statusRouter);
app.use("/api/public", publicRouter);
app.use("/api/members", membersRouter);
app.use("/api/clips", clipsRouter);
app.use("/api/market", marketRouter);
app.use("/api/info", infoRouter);
app.get("/api/catalog", (_req, res) => {
  res.json(catalog);
});

// En production, l'API sert aussi le site Angular compilé.
const site = fileURLToPath(new URL("../../app/dist/app/browser", import.meta.url));

if (existsSync(site)) {
  serveSite(app, site);
}

app.use((error: unknown, _req: Request, res: Response, _next: NextFunction) => {
  console.error("❌", error);

  if (res.headersSent) return; // réponse déjà partie : on ne peut que journaliser
  const status = error instanceof DiscordError && error.status < 500 ? error.status : 500;
  res.status(status).json({ error: status === 500 ? "Erreur interne" : (error as Error).message });
});
