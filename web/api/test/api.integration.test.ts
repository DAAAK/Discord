/**
 * Test de bout en bout de l'API (Discord simulé) sur une base PostgreSQL JETABLE.
 * Lancé seulement si TEST_DATABASE_URL est défini, et après que le schéma a été créé
 * (cd bot && TEST_DATABASE_URL=... pytest tests/test_database.py).
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { AddressInfo } from "node:net";
import { after, before, test } from "node:test";

import dotenv from "dotenv";

const TEST_URL = process.env.TEST_DATABASE_URL;

function productionUrl(): string | undefined {
  try {
    return dotenv.parse(readFileSync(new URL("../../../bot/.env", import.meta.url))).DATABASE_URL;
  } catch {
    return undefined;
  }
}

if (TEST_URL && TEST_URL === productionUrl()) {
  throw new Error("TEST_DATABASE_URL pointe vers la base du bot : refusé (les tests écrivent dans la base).");
}

const skip = !TEST_URL && "TEST_DATABASE_URL non défini";
const realFetch = globalThis.fetch;
const sent: { components: { components: { custom_id: string }[] }[] }[] = [];
let base = "";
let cookie = "";
let close = async () => {};

const json = (body: unknown, status = 200) => new Response(status === 204 ? null : JSON.stringify(body), { status });
const role = (id: string, name: string, position: number, managed = false) => ({
  id, name, position, managed, color: 0, permissions: "0",
});

// Faux Discord : un serveur "1" que l'utilisateur gère, un serveur "5" où il n'est pas.
async function fakeDiscord(input: string | URL | Request, init: RequestInit = {}) {
  const url = String(input);
  if (!url.startsWith("https://discord.com")) return realFetch(input, init);
  const path = url.replace("https://discord.com/api/v10", "");
  const isBot = String((init.headers as Record<string, string>)?.Authorization ?? "").startsWith("Bot");

  if (path === "/oauth2/token") return json({ access_token: "u" });
  if (path === "/users/@me") return json(isBot ? { id: "999" } : { id: "42", username: "dak", global_name: "Dak", avatar: null });
  if (path === "/users/@me/guilds") return json([{ id: "1", name: "Mine", icon: null, permissions: "32" }]);
  if (path.startsWith("/users/@me/guilds?limit")) {
    return json([
      { id: "1", name: "Mine", icon: null, approximate_member_count: 40 },
      { id: "5", name: "Other", icon: null, approximate_member_count: 10 },
    ]);
  }
  if (path === "/oauth2/applications/@me") return json({ owner: { id: "777" } });
  if (path === "/guilds/1?with_counts=true") {
    return json({
      id: "1", name: "Mine", icon: null, owner_id: "x",
      roles: [role("1", "@everyone", 0), role("204", "Bot", 5), role("201", "Membre", 1), role("202", "Admin", 10), role("203", "Booster", 2, true)],
    });
  }
  if (path === "/guilds/1/channels") {
    return json([
      { id: "10", name: "general", type: 0, position: 1, parent_id: "c" },
      { id: "c", name: "Texte", type: 4, position: 0, parent_id: null },
    ]);
  }
  if (path === "/guilds/1/members/999") return json({ roles: ["204"] });
  if (path === "/channels/10/messages" && init.method === "POST") {
    sent.push(JSON.parse(String(init.body)));
    return json({ id: "m1" });
  }
  return json({ message: `unknown ${path}` }, 404);
}

async function call(path: string, method = "GET", body?: unknown) {
  const res = await realFetch(base + path, {
    method,
    redirect: "manual",
    headers: { cookie, "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const setCookie = res.headers.get("set-cookie");
  if (setCookie) cookie = setCookie.split(";")[0];
  const text = await res.text();
  let parsed: any = text;
  try {
    parsed = JSON.parse(text);
  } catch {}
  return { status: res.status, body: parsed, location: res.headers.get("location") };
}

const G = "/api/guilds/1";

before(async () => {
  if (skip) return;
  Object.assign(process.env, {
    DATABASE_URL: TEST_URL, DISCORD_TOKEN: "bot", DISCORD_CLIENT_ID: "123", DISCORD_CLIENT_SECRET: "x",
    DISCORD_REDIRECT_URI: "http://localhost/api/auth/callback", SESSION_SECRET: "s", OWNER_IDS: "42",
  });
  globalThis.fetch = fakeDiscord as typeof fetch;

  const { pool } = await import("../src/db/pool.js");
  for (const table of ["UserXP", "LevelRoles", "Gifs", "Webtoons", "Streamers", "BotCommands", "AuditLog", "CommandStats", "GuildSettings"]) {
    await pool.query(`DELETE FROM ${table}`);
  }
  await pool.query(
    "INSERT INTO BotCommands (Name, Description, Module, StaffOnly) VALUES ('rank', 'Ton rang', 'xp', false), ('setup', 'Config', NULL, true)",
  );
  await pool.query("INSERT INTO UserXP (GuildId, UserId, UserName, XP, Level) VALUES (1, 100, 'alice', 500, 7), (1, 101, 'bob', 30, 1)");

  const { app } = await import("../src/app.js");
  const server = app.listen(0);
  await new Promise((resolve) => server.once("listening", resolve));
  base = `http://localhost:${(server.address() as AddressInfo).port}`;
  close = async () => {
    server.close();
    await pool.end();
  };

  const login = await call("/api/auth/login");
  await call(`/api/auth/callback?code=x&state=${new URL(login.location!).searchParams.get("state")}`);
});

after(() => close());

test("serveur : rôles donnables et catégories", { skip }, async () => {
  const { body } = await call(G);
  const assignable = Object.fromEntries(body.roles.map((r: { name: string; assignable: boolean }) => [r.name, r.assignable]));
  // Admin est au-dessus du rôle du bot, Booster est géré par Discord, Bot est le rôle du bot lui-même
  assert.deepEqual([assignable.Membre, assignable.Admin, assignable.Booster, assignable.Bot], [true, false, false, false]);
  assert.equal(body.categories[0]?.name, "Texte");
});

test("sans connexion → 401", { skip }, async () => {
  const res = await realFetch(`${base}${G}`);
  assert.equal(res.status, 401);
});

test("liste des commandes du bot (lue dans le code par le bot)", { skip }, async () => {
  assert.deepEqual((await call("/api/commands")).body, [
    { name: "setup", description: "Config", module: null, staff: true },
    { name: "rank", description: "Ton rang", module: "xp", staff: false },
  ]);
  assert.equal((await call(`${G}/content/help`)).status, 404); // plus modifiable à la main
});

test("réglages des modules", { skip }, async () => {
  assert.equal((await call(`${G}/options/xp`)).body.xpPerMessage, 5);
  assert.equal((await call(`${G}/options/xp`, "PUT", { xpPerMessage: -3 })).status, 400);
  const saved = await call(`${G}/options/xp`, "PUT", { xpPerMessage: 15, ignoredChannels: ["10"] });
  assert.equal(saved.body.xpPerMessage, 15);
  assert.equal(saved.body.cooldownSeconds, 120);
  assert.equal((await call(`${G}/options/music`)).status, 404);
});

test("récompenses de niveau", { skip }, async () => {
  assert.equal((await call(`${G}/level-roles/5`, "PUT", { roleId: "202" })).status, 400); // au-dessus du bot
  assert.equal((await call(`${G}/level-roles/5`, "PUT", { roleId: "201" })).status, 200);
  assert.deepEqual((await call(`${G}/level-roles`)).body, [{ level: 5, roleId: "201" }]);
  assert.equal((await call(`${G}/level-roles/5`, "DELETE")).status, 204);
});

test("classement et modification de l'XP", { skip }, async () => {
  const search = await call(`${G}/xp?search=ali`);
  assert.equal(search.body.total, 1);
  assert.equal((await call(`${G}/xp/101`, "PUT", { xp: 1000 })).status, 200);
  const bob = (await call(`${G}/xp`)).body.members.find((m: { userId: string }) => m.userId === "101");
  assert.equal(bob.level, 10);
  assert.equal((await call(`${G}/xp/999`, "PUT", { xp: 1 })).status, 404);
});

test("contenu : GIFs", { skip }, async () => {
  assert.equal((await call(`${G}/content/gifs`, "POST", { name: "hi", url: "https://x/y.gif" })).status, 201);
  assert.equal((await call(`${G}/content/gifs`, "POST", { name: "hi", url: "https://x/z.gif" })).status, 409);
  assert.equal((await call(`${G}/content/gifs/hi`, "PUT", { url: "https://x/new.gif" })).body.url, "https://x/new.gif");
  assert.deepEqual((await call(`${G}/content/gifs`)).body, [{ name: "hi", url: "https://x/new.gif" }]);
  assert.equal((await call(`${G}/content/gifs/hi`, "DELETE")).status, 204);
  assert.equal((await call(`${G}/content/nope`)).status, 404);
});

test("contenu : streamers (ID Discord exact)", { skip }, async () => {
  const userId = "123456789012345678";
  assert.equal((await call(`${G}/content/streamers`, "POST", { userId, twitchUsername: "Alice_TV" })).status, 201);
  assert.deepEqual((await call(`${G}/content/streamers`)).body, [{ userId, twitchUsername: "alice_tv" }]);
});

test("panneau de rôles", { skip }, async () => {
  assert.equal((await call(`${G}/role-panels`, "POST", { channelId: "10", title: "Rôles", roleIds: ["202"] })).status, 400);
  assert.equal((await call(`${G}/role-panels`, "POST", { channelId: "10", title: "Rôles", roleIds: ["201"] })).status, 201);
  assert.equal(sent.at(-1)?.components[0].components[0].custom_id, "rolepanel:201");
});

test("historique et statistiques propriétaire", { skip }, async () => {
  const audit = (await call(`${G}/audit`)).body;
  assert.ok(audit.length >= 5 && audit.every((e: { source: string }) => e.source === "site"));

  const { pool } = await import("../src/db/pool.js");
  await pool.query("INSERT INTO CommandStats (GuildId, Command, Uses) VALUES (1, 'rank', 7), (5, 'play', 3), (1, 'play', 1)");
  const stats = (await call("/api/owner/stats")).body;
  assert.equal(stats.guildCount, 2);
  assert.equal(stats.topCommands[0].command, "rank");
  assert.equal(stats.guilds.find((g: { id: string }) => g.id === "1").commandUses, 8);
});
