import { randomBytes } from "node:crypto";

import { Router } from "express";

import { isOwner, requireLogin } from "../access.js";
import { config } from "../config.js";
import { authorizeUrl, exchangeCode, fetchUser } from "../discord/oauth.js";

export const authRouter = Router();

// 1. Le site redirige vers Discord (« Se connecter avec Discord »)
authRouter.get("/login", (req, res) => {
  const state = randomBytes(16).toString("hex");
  req.session.oauthState = state;
  res.redirect(authorizeUrl(state));
});

// 2. Discord revient ici avec un code, qu'on échange contre un token
authRouter.get("/callback", async (req, res) => {
  const { code, state } = req.query;

  if (typeof code !== "string" || !state || state !== req.session.oauthState) {
    res.redirect(`${config.publicUrl}/?error=login`);
    return;
  }

  const accessToken = await exchangeCode(code);
  const user = await fetchUser(accessToken);

  req.session.regenerate((error) => {
    if (error) {
      res.redirect(`${config.publicUrl}/?error=login`);
      return;
    }

    req.session.accessToken = accessToken;
    req.session.user = user;
    req.session.save(() => res.redirect(`${config.publicUrl}/servers`));
  });
});

authRouter.post("/logout", (req, res) => {
  req.session.destroy(() => res.status(204).end());
});

authRouter.get("/me", requireLogin, async (req, res) => {
  res.json({ user: req.session.user, isOwner: await isOwner(req) });
});
