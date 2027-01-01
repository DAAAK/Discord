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
// Faux bot : son API interne (statut, aperçus, musiques), avec le jeton partagé.
const botQueries: URLSearchParams[] = [];
const resets: [string, unknown][] = [];
const clipPosts: unknown[] = [];
const marketPosts: [string, unknown][] = [];
const UPLOAD_KEY = "k".repeat(32);
function fakeBot(url: URL, init: RequestInit) {
  if ((init.headers as Record<string, string>)?.Authorization !== "Bearer t") return json({ error: "Jeton invalide" }, 401);
  botQueries.push(url.searchParams);
  if (url.pathname === "/health") return json({ online: true, latencyMs: 40, guilds: 2, members: 50, uptimeSeconds: 60 });
  if (url.pathname === "/preview/welcome" || url.pathname === "/preview/profile") return new Response(new Uint8Array([137, 80, 78, 71]), { headers: { "Content-Type": "image/png" } });
  if (url.pathname.startsWith("/reset/") && init.method === "POST") {
    resets.push([url.pathname, JSON.parse(String(init.body))]);
    return ["/reset/xp", "/reset/economy", "/reset/timers"].includes(url.pathname) ? json({ count: 2 }) : json({ error: "Remise à zéro inconnue" }, 400);
  }
  if (url.pathname === "/clips/upload" && init.method === "POST") {
    clipPosts.push({ query: Object.fromEntries(url.searchParams), bytes: (init.body as Uint8Array).length });
    return json({ url: "https://discord.com/channels/1/10/5", channel: "clips" });
  }
  if (url.pathname.startsWith("/gacha/") && init.method === "POST") {
    const body = JSON.parse(String(init.body));
    marketPosts.push([url.pathname, body]);
    return body.price === 1 ? json({ error: "❌ Le prix a changé entre-temps" }, 400) : json({ ok: true });
  }
  if (url.pathname === "/gacha/best") {
    const page = Number(url.searchParams.get("page"));
    const size = Number(url.searchParams.get("size") ?? 10);
    if (page > 5000 / size - 1) return json({ error: "Page invalide" }, 400);
    return json({ page, size, lastPage: 5000 / size - 1, cards: [
      { rank: page * size + 1, id: 52, name: "Luffy", anime: "One Piece", image: null, url: null, rarity: "mythic", owner: "100" },
      { rank: page * size + 2, id: 53, name: "Gojo", anime: "JJK", image: null, url: null, rarity: "mythic", owner: "42" },
      { rank: page * size + 3, id: 54, name: "Levi", anime: "SNK", image: null, url: null, rarity: "mythic", owner: null },
    ] });
  }
  if (url.pathname === "/quests") {
    return json({ enabled: true, rewards: { dailyCoins: 50 }, periods: [
      { scope: "daily", endsAt: "2026-12-24T00:00:00+01:00", quests: [{ key: "messages", emoji: "💬", target: 30, progress: 4, done: false, label: { fr: "Envoie 30 messages", en: "Send 30 messages" } }] },
    ], user: url.searchParams.get("user") });
  }
  if (url.pathname === "/gacha/search") {
    return json({ loaded: 5000, total: 5000, cards: [
      { rank: 7, id: 55, name: "Zoro Roronoa", anime: url.searchParams.get("q"), image: null, url: null, rarity: "mythic", owner: "42" },
    ] });
  }
  if (url.pathname === "/music/search") return json({ tracks: [{ title: "Hello", url: "https://youtu.be/1", duration: 200 }] });
  if (url.pathname === "/music/playlist") {
    return json({ title: "Mix", tracks: [{ title: "A", url: "https://youtu.be/a" }, { title: "B", url: "https://youtu.be/b" }, { title: "Bad", url: "javascript:x" }] });
  }
  return json({ error: "inconnu" }, 404);
}

async function fakeDiscord(input: string | URL | Request, init: RequestInit = {}) {
  const url = String(input);
  if (url.startsWith("http://bot.internal")) return fakeBot(new URL(url), init);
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
  // Serveur "5" : la personne connectée (42) en est la propriétaire (et propriétaire du bot, donc accès)
  if (path === "/guilds/5?with_counts=true") return json({ id: "5", name: "Other", icon: null, owner_id: "42", roles: [] });
  if (path === "/guilds/1/channels") {
    return json([
      { id: "10", name: "general", type: 0, position: 1, parent_id: "c" },
      { id: "c", name: "Texte", type: 4, position: 0, parent_id: null },
    ]);
  }
  if (path === "/guilds/1/members/999") return json({ roles: ["204"] });
  if (path === "/guilds/1/members?limit=1000&after=0") {
    return json([
      { nick: null, avatar: null, user: { id: "100", username: "alice", global_name: "Alice", avatar: null } },
      { nick: "Caro", avatar: null, user: { id: "102", username: "carol", avatar: null } },
      { nick: null, avatar: null, user: { id: "999", username: "bot", avatar: null, bot: true } },
    ]);
  }
  if (path === "/guilds/1/members/100") return json({ roles: [], nick: null, avatar: null, user: { id: "100", username: "alice", global_name: "Alice", avatar: null } });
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
    BOT_API_URL: "http://bot.internal", BOT_API_TOKEN: "t",
    CLIP_UPLOAD_KEYS: `${UPLOAD_KEY}:1:42`,
  });
  globalThis.fetch = fakeDiscord as typeof fetch;

  const { pool } = await import("../src/db/pool.js");
  for (const table of ["Playlists", "UserXP", "LevelRoles", "Gifs", "Webtoons", "Streamers", "BotCommands", "AuditLog", "CommandStats", "GuildSettings", "GachaCards", "ServerActivity", "QuizWins", "Wallets", "ShopItems", "ShopPurchases", "MemberBadges", "GachaAnimes", "GachaTrios", "GachaMarket"]) {
    await pool.query(`DELETE FROM ${table}`);
  }
  await pool.query(
    "INSERT INTO BotCommands (Name, Description, Module, StaffOnly) VALUES ('rank', 'Affiche le rang et l''XP d''un utilisateur.', 'xp', false), ('setup', 'Config', NULL, true), ('inconnue', 'Pas dans commands.json', 'xp', false)",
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
    { name: "config", description: "⚙️ Configure le bot : modules et salons du serveur.", nameEn: "setup",
      descriptionEn: "⚙️ Set up the bot: this server's modules and channels.", module: null, staff: true },
    { name: "inconnue", description: "Pas dans commands.json", nameEn: "inconnue", descriptionEn: null, module: "xp", staff: false },
    { name: "rang", description: "📈 Ton niveau et ton XP (ou ceux d'un membre).", nameEn: "rank",
      descriptionEn: "📈 Your level and XP (or a member's).", module: "xp", staff: false },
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

test("gacha : délai réglable, raretés et collectionneurs", { skip }, async () => {
  const { pool } = await import("../src/db/pool.js");
  await pool.query(
    `INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Rarity, PopularityRank, Copies) VALUES
     (1, 100, 1, 'Gojo', 'mythic', 1, 2), (1, 100, 2, 'Nobody', 'common', 4000, 1), (1, 101, 3, 'Miku', 'legendary', 90, 1)`,
  );
  assert.equal((await call(`${G}/options/gacha`)).body.cooldownMinutes, 60);
  assert.equal((await call(`${G}/options/gacha`, "PUT", { cooldownMinutes: 1 })).status, 400);
  assert.equal((await call(`${G}/options/gacha`, "PUT", { cooldownMinutes: 120 })).body.cooldownMinutes, 120);
  assert.equal((await call(`${G}/options/gacha`)).body.rollsPerCooldown, 5);
  assert.equal((await call(`${G}/options/gacha`, "PUT", { rollsPerCooldown: 0 })).status, 400);

  // Chances des raretés : réglables, 2 décimales max, et les cinq font toujours 100 %
  assert.equal((await call(`${G}/options/gacha`)).body.chanceMythic, 0.25);
  const unbalanced = await call(`${G}/options/gacha`, "PUT", { chanceMythic: 1 });
  assert.equal(unbalanced.status, 400);
  assert.match(unbalanced.body.error, /100 %.*100\.75/);
  assert.equal((await call(`${G}/options/gacha`, "PUT", { chanceMythic: 0.123, chanceCommon: 63.877 })).status, 400);
  const changed = await call(`${G}/options/gacha`, "PUT", { chanceMythic: 0.29, chanceCommon: 63.71 });
  assert.equal(changed.status, 200);
  assert.equal(changed.body.chanceMythic, 0.29);

  const { body } = await call(`${G}/gacha`);
  assert.equal(body.rarities.length, 5);
  assert.equal(body.rarities.find((r: any) => r.key === "mythic").chance, 0.29);
  assert.deepEqual(body.collectors[0], { userId: "100", userName: "alice", unique: 2, rolls: 3, bestName: "Gojo", bestRarity: "mythic" });
  assert.equal(body.collectors[1].userName, "bob");
  // Valeur de collection : mythique 100 + commun 1 ; légendaire 30
  assert.deepEqual(body.value.map((v: any) => [v.userId, v.value, v.cards]), [["100", 101, 2], ["101", 30, 1]]);
  assert.ok(Array.isArray(body.trios));
});

test("draft à l'aveugle : persos du fichier, stats corrigées, retirés, ajoutés, annulés", { skip }, async () => {
  const gojo = 127691;
  const list = async () => (await call(`${G}/draft`)).body as { stats: { key: string }[]; characters: { id: number; rarity: string; stats: Record<string, number>; removed: boolean; changed: boolean; base: boolean }[] };
  const start = await list();
  assert.equal(start.stats.length, 5);
  assert.equal(start.characters.find((c) => c.id === gojo)?.rarity, "mythic");
  assert.ok(start.characters.length >= 150);
  const stats = { strength: 3, speed: 4, abilities: 5, iq: 6, durability: 7 };
  assert.equal((await call(`${G}/draft/${gojo}`, "PUT", { stats: { ...stats, iq: 11 } })).status, 400);
  assert.equal((await call(`${G}/draft/${gojo}`, "PUT", { stats })).body.stats.iq, 6);
  assert.deepEqual((await list()).characters.find((c) => c.id === gojo)?.stats, stats);
  assert.equal((await call(`${G}/draft/40`, "PUT", { removed: true })).body.removed, true);
  assert.equal((await call(`${G}/draft/999999`, "PUT", { stats })).status, 400); // perso inconnu sans nom
  assert.equal((await call(`${G}/draft/999999`, "PUT", { name: "Nouveau", stats, rarity: "divine" })).status, 400);
  const added = await call(`${G}/draft/999999`, "PUT", { name: "Nouveau", anime: "Anime", stats, rarity: "rare" });
  assert.equal(added.body.base, false);
  assert.equal(added.body.rarity, "rare");
  assert.equal((await list()).characters.find((c) => c.id === gojo)?.stats.iq, 6);
  // Chances par rareté : un Mythique tombe moins qu'un Légendaire (poids réglables)
  assert.equal((await call(`${G}/options/games`)).body.draftWeightMythic, 1);
  assert.equal((await call(`${G}/options/games`, "PUT", { draftWeightMythic: -1 })).status, 400);
  assert.equal((await call(`${G}/options/games`, "PUT", { draftWeightLegendary: 10 })).body.draftWeightLegendary, 10);
  const after = await list();
  assert.equal(after.characters.find((c) => c.id === 40)?.removed, true);
  assert.equal(after.characters.length, start.characters.length + 1);
  assert.equal((await call(`${G}/draft/${gojo}`, "DELETE")).status, 204);
  assert.equal((await list()).characters.find((c) => c.id === gojo)?.stats.speed, 10); // stats de départ
  assert.equal((await call(`${G}/draft/${gojo}`, "DELETE")).status, 404);
  assert.equal((await call(`${G}/draft/search?q=a`)).body.length, 0); // trop court : pas d'appel à AniList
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

test("statut du bot (page publique) et aperçus des cartes", { skip }, async () => {
  const status = await realFetch(`${base}/api/status`).then((res) => res.json());
  assert.deepEqual([status.reachable, status.online, status.guilds], [true, true, 2]);

  const preview = await realFetch(`${base}${G}/preview/welcome?joining=0&message=Salut&language=en`, { headers: { cookie } });
  assert.equal(preview.headers.get("content-type"), "image/png");
  // La photo est celle de la personne connectée, sur ce serveur
  assert.deepEqual(Object.fromEntries(botQueries.at(-1)!), { guild: "1", user: "42", language: "en", joining: "0", message: "Salut" });
  const profile = await realFetch(`${base}${G}/preview/profile`, { headers: { cookie } });
  assert.equal(profile.headers.get("content-type"), "image/png");
  assert.equal((await call(`${G}/preview/autre`)).status, 404);
});

test("langue du serveur : textes par défaut traduits, valeurs perso gardées", { skip }, async () => {
  assert.equal((await call(`${G}/options/general`, "PUT", { language: "de" })).status, 400);
  assert.equal((await call(`${G}/options/general`, "PUT", { language: "en" })).body.language, "en");
  assert.match((await call(`${G}/options/welcome`)).body.joinMessage, /^Welcome/);

  await call(`${G}/options/welcome`, "PUT", { leaveMessage: "Bye {name}" });
  await call(`${G}/options/general`, "PUT", { language: "fr" });
  const welcome = (await call(`${G}/options/welcome`)).body;
  assert.match(welcome.joinMessage, /^Bienvenue/); // valeur par défaut : suit la langue
  assert.equal(welcome.leaveMessage, "Bye {name}"); // valeur personnalisée : gardée
});

test("playlists : créer, renommer, morceaux, ordre, import, supprimer", { skip }, async () => {
  const P = `${G}/playlists`;
  const created = await call(P, "POST", { name: "Saloon" });
  assert.equal(created.status, 201);
  assert.equal((await call(P, "POST", { name: "saloon" })).status, 409);
  const id = created.body.id;

  assert.equal((await call(`${P}/${id}`, "PATCH", { name: "Saloon du soir" })).status, 200);
  assert.equal((await call(`${G}/music/search?q=hello`)).body[0].title, "Hello");

  assert.equal((await call(`${P}/${id}/tracks`, "POST", { title: "X", url: "javascript:alert(1)" })).status, 400);
  await call(`${P}/${id}/tracks`, "POST", { title: "Un", url: "https://youtu.be/1", duration: 100 });
  const imported = await call(`${P}/${id}/import`, "POST", { url: "https://youtube.com/playlist?list=x" });
  assert.deepEqual([imported.body.added, imported.body.skipped], [2, 1]);

  const tracks = imported.body.tracks as { id: string; title: string; position: number }[];
  assert.deepEqual(tracks.map((t) => t.title), ["Un", "A", "B"]);

  const reordered = await call(`${P}/${id}/order`, "PUT", { trackIds: [tracks[2].id, tracks[0].id, tracks[1].id] });
  assert.deepEqual(reordered.body.map((t: { title: string }) => t.title), ["B", "Un", "A"]);
  assert.equal((await call(`${P}/${id}/order`, "PUT", { trackIds: [tracks[0].id] })).status, 400);

  const afterRemove = await call(`${P}/${id}/tracks/${tracks[0].id}`, "DELETE");
  assert.deepEqual(afterRemove.body.map((t: { title: string; position: number }) => [t.title, t.position]), [["B", 1], ["A", 2]]);

  const list = (await call(P)).body;
  assert.deepEqual([list[0].name, list[0].trackCount, list[0].userId], ["Saloon du soir", 2, "42"]);

  assert.equal((await call(`${P}/${id}`, "DELETE")).status, 204);
  assert.equal((await call(`${P}/${id}/tracks`)).status, 404);
});

test("page publique d'un membre : XP, rang, collection, quiz ; désactivable par le serveur", { skip }, async () => {
  const { pool } = await import("../src/db/pool.js");
  await pool.query(
    `INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Anime, Rarity, PopularityRank, Copies)
     VALUES (1, 100, 7, 'Luffy', 'One Piece', 'mythic', 2, 2), (1, 100, 8, 'Kenma', 'Haikyu', 'epic', 500, 1),
            (1, 101, 9, 'Zoro', 'One Piece', 'legendary', 5, 1)`,
  );
  // Trio de One Piece (cache AniList du bot) : Luffy à lui, Zoro chez bob, Sanji libre
  await pool.query(
    `INSERT INTO GachaAnimes (Anime, Cover, Trio) VALUES ('One Piece', 'https://img/op.jpg',
       '[{"id": 7, "name": "Luffy", "image": null}, {"id": 9, "name": "Zoro", "image": null}, {"id": 10, "name": "Sanji", "image": null}]')`,
  );
  await pool.query("INSERT INTO QuizWins (GuildId, UserId, Wins) VALUES (1, 100, 3)");

  const page = await realFetch(`${base}/api/public/members/1/100`); // sans cookie : public
  const body = (await page.json()) as any;
  assert.equal(page.status, 200);
  assert.equal(body.member.name, "Alice");
  const board = await call(`${G}/xp`); // même rang que le classement du site
  const position = board.body.members.findIndex((m: { userId: string }) => m.userId === "100") + 1;
  assert.ok(position > 0);
  assert.equal(body.xp.rank, position);
  const ranks = body.cards.map((c: { popularityRank: number }) => c.popularityRank);
  assert.ok(["Luffy", "Kenma"].every((name) => body.cards.some((c: { name: string }) => c.name === name)));
  assert.deepEqual(ranks, [...ranks].sort((a, b) => a - b)); // les plus rares d'abord
  assert.equal(body.quizWins, 3);
  assert.deepEqual(body.animes.map((a: { anime: string; count: number }) => [a.anime, a.count]), [["Haikyu", 1], ["One Piece", 1]]);
  const onePiece = body.animes.find((a: { anime: string }) => a.anime === "One Piece");
  assert.equal(onePiece.cover, "https://img/op.jpg");
  assert.equal(onePiece.trioDone, false);
  assert.deepEqual(onePiece.trio.map((c: { name: string; mine: boolean; owner: string | null }) => [c.name, c.mine, c.owner]),
    [["Luffy", true, null], ["Zoro", false, "bob"], ["Sanji", false, null]]);
  assert.deepEqual([onePiece.tier, onePiece.crown], [null, false]); // 1 perso : sous le seuil Bronze (5)

  // Paliers de collection : seuil Bronze à 1 perso → palier et couronne (égalité avec bob : le premier arrivé, puis l'ID)
  assert.equal((await call(`${G}/options/gacha`, "PUT", { tierBronzeAffinity: 101 })).status, 400);
  assert.equal((await call(`${G}/options/gacha`, "PUT", { tierBronzeCount: 1 })).status, 200);
  const tiered = (await (await realFetch(`${base}/api/public/members/1/100`)).json()) as any;
  assert.deepEqual(tiered.animes.map((a: any) => [a.anime, a.tier, a.crown]), [["Haikyu", "bronze", true], ["One Piece", "bronze", true]]);
  assert.deepEqual(tiered.tiers.map((t: { key: string }) => t.key), ["bronze", "silver", "gold", "diamond"]);
  const leaders = (await call(`${G}/gacha`)).body.animeLeaders;
  assert.deepEqual(leaders.map((l: any) => [l.anime, l.userId, l.count, l.tier]), [["Haikyu", "100", 1, "bronze"], ["One Piece", "100", 1, "bronze"]]);
  await call(`${G}/options/gacha`, "PUT", { tierBronzeCount: 5 });

  const card = await realFetch(`${base}/api/public/members/1/100/card.png`);
  assert.equal(card.status, 200);
  assert.equal(card.headers.get("content-type"), "image/png");

  assert.equal((await realFetch(`${base}/api/public/members/1/555`)).status, 404); // pas membre
  assert.equal((await realFetch(`${base}/api/public/members/1/abc`)).status, 404);

  await call(`${G}/options/general`, "PUT", { publicProfiles: false });
  assert.equal((await realFetch(`${base}/api/public/members/1/100`)).status, 404); // inconnu : non
  assert.equal((await call("/api/public/members/1/100")).status, 200); // membre connecté : oui
  await call(`${G}/options/general`, "PUT", { publicProfiles: true });
});

test("statistiques du serveur : jours complétés, heures de pointe dans le fuseau demandé", { skip }, async () => {
  const { pool } = await import("../src/db/pool.js");
  await pool.query(
    `INSERT INTO ServerActivity (GuildId, Bucket, Messages, VoiceMinutes, Joins, Leaves)
     VALUES (1, date_trunc('hour', NOW()), 12, 30, 2, 1)`,
  );

  const utc = await call(`${G}/stats?days=7&tz=UTC`);
  assert.equal(utc.status, 200);
  assert.equal(utc.body.days.length, 7);
  assert.deepEqual(utc.body.days.at(-1), { day: utc.body.days.at(-1).day, messages: 12, voiceMinutes: 30, joins: 2, leaves: 1 });
  assert.equal(utc.body.hours.length, 24);
  assert.equal(utc.body.hours[new Date().getUTCHours()].messages, 12);

  const tokyo = await call(`${G}/stats?days=7&tz=Asia/Tokyo`);
  assert.equal(tokyo.body.hours[(new Date().getUTCHours() + 9) % 24].messages, 12);
  assert.equal((await call(`${G}/stats?tz=Pas/UnFuseau`)).body.timeZone, "UTC");
});

test("liste des membres : réservée aux membres, classés, sans les bots, avec recherche", { skip }, async () => {
  const servers = await call("/api/members");
  assert.deepEqual(servers.body.map((g: { id: string }) => g.id), ["1"]); // le serveur 5 : pas membre

  const list = await call("/api/members/1");
  assert.equal(list.status, 200);
  assert.deepEqual(list.body.members.map((m: { name: string }) => m.name), ["Alice", "Caro"]);
  assert.equal(list.body.members[0].cards > 0, true);
  assert.equal(list.body.members[1].rank, null); // pas encore d'XP

  assert.deepEqual((await call("/api/members/1?search=car")).body.members.map((m: { id: string }) => m.id), ["102"]);
  assert.notEqual((await call("/api/members/5")).status, 200); // propriétaire du bot : accès, mais serveur inconnu
  assert.equal((await realFetch(`${base}/api/members/1`)).status, 401); // pas connecté
});

test("économie : réglages, boutique (plus de rôle ni d'article géré par un admin), plus riches, soldes sur les pages des membres", { skip }, async () => {
  const { pool } = await import("../src/db/pool.js");
  await pool.query("INSERT INTO Wallets (GuildId, UserId, Balance) VALUES (1, 100, 50), (1, 102, 900), (1, 101, 0)");

  assert.equal((await call(`${G}/options/economy`)).body.dailyAmount, 100);
  assert.equal((await call(`${G}/options/economy`, "PUT", { maxBet: 0 })).status, 400);
  assert.equal((await call(`${G}/options/economy`, "PUT", { currencyName: "écus", dailyAmount: 250 })).body.currencyName, "écus");
  assert.equal((await call(`${G}/options/economy`, "PUT", { chestChannels: ["#général"] })).status, 400);
  assert.equal((await call(`${G}/options/economy`, "PUT", { chestItemChance: 101 })).status, 400);
  const chests = await call(`${G}/options/economy`, "PUT", { chestChannels: ["300"], chestEveryMinutes: 30, wheelJackpot: 5000 });
  assert.deepEqual([chests.body.chestChannels, chests.body.chestEveryMinutes, chests.body.wheelJackpot], [["300"], 30, 5000]);

  const item = { kind: "wheel_spin", name: "Tours", description: "3 tours de roue", price: 500, amount: 3, stock: 3 };
  for (const kind of ["role", "custom", "magie", undefined]) { // rôle et récompense gérée par un admin : retirés
    assert.equal((await call(`${G}/economy/items`, "POST", { ...item, kind, roleId: "201" })).status, 400);
  }
  assert.equal((await call(`${G}/economy/items`, "POST", { ...item, price: 0 })).status, 400);
  assert.equal((await call(`${G}/economy/items`, "POST", { ...item, amount: 51 })).status, 400);
  const created = await call(`${G}/economy/items`, "POST", item);
  assert.equal(created.status, 201);
  assert.deepEqual([created.body.amount, created.body.stock, created.body.roleId], [3, 3, null]);
  assert.equal((await call(`${G}/economy/items`, "POST", { kind: "double_win", name: "Double", price: 100, amount: 0 })).status, 400);
  const double = await call(`${G}/economy/items`, "POST", { kind: "double_win", name: "Double", price: 100, amount: 2 });
  assert.deepEqual([double.body.kind, double.body.amount, double.body.stock], ["double_win", 2, null]);

  // Les autres types : boost d'XP, pack d'XP, tirage gacha, bouclier, couleur, crime
  const boost = { kind: "xp_boost", name: "XP x2", price: 300, amount: 200, durationHours: 24 };
  assert.equal((await call(`${G}/economy/items`, "POST", { ...boost, amount: 500 })).status, 400);
  assert.equal((await call(`${G}/economy/items`, "POST", { ...boost, durationHours: null })).status, 400);
  const madeBoost = await call(`${G}/economy/items`, "POST", { ...boost, roleId: "201" });
  assert.deepEqual([madeBoost.body.kind, madeBoost.body.amount, madeBoost.body.durationHours, madeBoost.body.roleId],
    ["xp_boost", 200, 24, null]); // champ inutile (rôle) ignoré
  assert.equal((await call(`${G}/economy/items`, "POST", { kind: "gacha", name: "Ticket", price: 9, rarity: "dieu" })).status, 400);
  const ticket = await call(`${G}/economy/items`, "POST", { kind: "gacha", name: "Ticket", price: 900, rarity: "epic", amount: 7 });
  assert.deepEqual([ticket.body.rarity, ticket.body.amount], ["epic", null]);
  assert.equal((await call(`${G}/economy/items`, "POST", { kind: "xp_pack", name: "XP", price: 5, amount: 0 })).status, 400);
  assert.equal((await call(`${G}/economy/items`, "POST", { kind: "gacha_pack", name: "P", price: 9, amount: 11 })).status, 400);
  assert.equal((await call(`${G}/economy/items`, "POST", { kind: "daily_double", name: "D", price: 9, amount: 0 })).status, 400);
  assert.equal((await call(`${G}/economy/items`, "POST", { kind: "badge", name: "Roi", price: 9, emoji: " " })).status, 400);
  const badge = await call(`${G}/economy/items`, "POST", { kind: "badge", name: "Roi", price: 2000, emoji: " 👑 " });
  assert.equal(badge.body.emoji, "👑");
  const coinBoost = await call(`${G}/economy/items`, "POST", { kind: "coin_boost", name: "C", price: 2500, amount: 200, durationHours: 12 });
  assert.deepEqual([coinBoost.body.amount, coinBoost.body.durationHours], [200, 12]);
  for (const kind of ["mystery_box", "golden_poster"]) {
    assert.equal((await call(`${G}/economy/items`, "POST", { kind, name: kind, price: 3000 })).status, 201);
  }
  for (const kind of ["streak_shield", "color", "crime"]) {
    assert.equal((await call(`${G}/economy/items`, "POST", { kind, name: kind, price: 50 })).status, 201);
  }

  const updated = await call(`${G}/economy/items/${created.body.id}`, "PUT", { ...item, price: 450, enabled: false });
  assert.equal(updated.body.price, 450);
  assert.equal(updated.body.enabled, false);
  assert.equal((await call(`${G}/economy/items/999999`, "PUT", item)).status, 404);

  const overview = await call(`${G}/economy`);
  assert.deepEqual(overview.body.items.map((i: { name: string }) => i.name),
    ["streak_shield", "color", "crime", "Double", "XP x2", "Tours", "Ticket", "Roi", "C", "mystery_box",
      "golden_poster"]);
  assert.deepEqual(overview.body.richest.map((r: { userId: string }) => r.userId), ["102", "100"]);
  assert.equal(overview.body.coins, 950);
  assert.equal(overview.body.holders, 2);

  assert.equal((await call(`${G}/economy/items/${double.body.id}`, "DELETE")).status, 204);
  assert.equal((await call(`${G}/economy/items/${double.body.id}`, "DELETE")).status, 404);

  const page = (await (await realFetch(`${base}/api/public/members/1/100`)).json()) as any;
  assert.deepEqual(page.economy, { name: "écus", emoji: "🪙", balance: 50, rank: 2 });
  assert.deepEqual(page.badges, []);
  await pool.query("INSERT INTO MemberBadges (GuildId, UserId, ItemId, Emoji, Name) VALUES (1, 100, 1, '👑', 'Roi')");
  const withBadge = (await (await realFetch(`${base}/api/public/members/1/100`)).json()) as any;
  assert.deepEqual(withBadge.badges, [{ emoji: "👑", name: "Roi" }]);

  const richest = await call("/api/members/1?sort=coins");
  assert.deepEqual(richest.body.members.map((m: { name: string }) => m.name), ["Caro", "Alice"]);
  assert.equal(richest.body.members[0].coins, 900);
  assert.equal(richest.body.currency.name, "écus");
});

test("remises à zéro : seulement le propriétaire du serveur, faites par le bot, notées dans l'historique", { skip }, async () => {
  assert.equal((await call(G)).body.isGuildOwner, false);
  assert.equal((await call(`${G}/resets/xp`, "POST", {})).status, 403); // pas propriétaire de "1"
  assert.equal(resets.length, 0);

  const owned = "/api/guilds/5";
  assert.equal((await call(`${owned}/resets/magie`, "POST", {})).status, 404);
  assert.equal((await call(`${owned}/resets/xp`, "POST", { userId: "abc" })).status, 400);
  assert.deepEqual((await call(`${owned}/resets/xp`, "POST", { userId: "100" })).body, { count: 2 });
  assert.deepEqual((await call(`${owned}/resets/economy`, "POST", {})).body, { count: 2 });
  assert.deepEqual((await call(`${owned}/resets/timers`, "POST", { userId: "100" })).body, { count: 2 });
  assert.deepEqual(resets, [["/reset/xp", { guild: "5", user: "100" }], ["/reset/economy", { guild: "5", user: null }],
    ["/reset/timers", { guild: "5", user: "100" }]]);

  const { pool } = await import("../src/db/pool.js");
  const { rows } = await pool.query("SELECT Action AS action FROM AuditLog WHERE GuildId = 5 ORDER BY Id");
  assert.deepEqual(rows.map((r) => r.action), ["xp.reset", "economy.reset_all", "timers.reset"]);
});


test("clips Medal : envoi automatique avec la clé, posté au nom du membre lié à la clé", { skip }, async () => {
  const upload = (key: string, query: string, body = new Uint8Array([0, 0, 0, 24, 102, 116, 121, 112])) =>
    realFetch(`${base}/api/clips/upload?${query}`, {
      method: "POST", body, headers: { Authorization: `Bearer ${key}`, "Content-Type": "video/mp4" },
    });

  assert.equal((await upload("mauvaise", "seconds=20")).status, 401);
  assert.equal((await upload(UPLOAD_KEY, "seconds=abc")).status, 400);
  assert.equal((await upload(UPLOAD_KEY, "seconds=20", new Uint8Array())).status, 400);

  const posted = await upload(UPLOAD_KEY, "seconds=20&title=1v4&game=Valorant&guild=5&user=7");
  assert.deepEqual(await posted.json(), { url: "https://discord.com/channels/1/10/5", channel: "clips" });
  // Serveur et membre viennent de la clé, jamais de la requête
  assert.deepEqual(clipPosts, [{ query: { guild: "1", user: "42", seconds: "20", title: "1v4", game: "Valorant" }, bytes: 8 }]);
});

test("marché gacha : ventes avec vendeur, mes persos à vendre, actions transmises au bot", { skip }, async () => {
  const { pool } = await import("../src/db/pool.js");
  await pool.query(
    `INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Rarity, PopularityRank, Copies) VALUES
     (1, 42, 50, 'Zoro', 'legendary', 60, 1), (1, 42, 51, 'Nami', 'rare', 900, 1), (1, 100, 52, 'Luffy', 'mythic', 2, 1)
     ON CONFLICT DO NOTHING`,
  );
  await pool.query(
    `INSERT INTO GachaMarket (GuildId, CharacterId, SellerId, Price) VALUES
     (1, 52, 100, 5000), (1, 50, 42, 800), (1, 999, 100, 10)`, // 999 : plus chez le vendeur, ignorée
  );

  const { body } = await call("/api/market/1");
  assert.equal(body.guild.name, "Mine");
  assert.equal(body.rarities.length, 5);
  assert.deepEqual(
    body.sales.map((s: any) => [s.characterId, s.price, s.sellerName, s.mine]).sort(),
    [[50, 800, null, true], [52, 5000, "Alice", false]],
  );
  assert.deepEqual(body.cards.map((c: any) => c.name), ["Nami"]); // Zoro est déjà en vente

  assert.deepEqual((await call("/api/market/1/buy", "POST", { character: 52, price: 5000 })).body, { ok: true });
  assert.equal((await call("/api/market/1/buy", "POST", { character: 52, price: 1 })).status, 400);
  assert.equal((await call("/api/market/1/sell", "POST", { character: "abc", price: 10 })).status, 400);
  assert.equal((await call("/api/market/1/sell", "POST", { character: 51, price: -5 })).status, 400);
  assert.deepEqual((await call("/api/market/1/cancel", "POST", { character: 50 })).body, { ok: true });
  assert.deepEqual(marketPosts.map(([path, b]: [string, any]) => [path, b.guild, b.user, b.character]), [
    ["/gacha/buy", "1", "42", 52], ["/gacha/buy", "1", "42", 52], ["/gacha/cancel", "1", "42", 50],
  ]);
  assert.equal((await call("/api/market/abc")).status, 403);
  assert.equal((await realFetch(`${base}/api/market/1`)).status, 401); // pas connecté

  // Meilleures cartes : la page du bot, avec le nom des propriétaires et « à toi »
  const best = (await call("/api/market/1/best?page=2")).body;
  assert.equal(best.guild.name, "Mine");
  assert.equal(best.rarities.length, 5);
  assert.equal(best.lastPage, 99);
  assert.deepEqual(best.cards.map((c: any) => [c.rank, c.name, c.ownerName, c.mine]),
    [[101, "Luffy", "Alice", false], [102, "Gojo", null, true], [103, "Levi", null, false]]);
  assert.equal((await call("/api/market/1/best?page=-1")).status, 400);
  assert.equal((await call("/api/market/1/best?page=100")).status, 400);
  assert.equal((await call("/api/market/abc/best")).status, 403);
  const found = (await call("/api/market/1/search?q=%20one%20piece%20")).body;
  assert.deepEqual(found.cards.map((c: any) => [c.rank, c.name, c.anime, c.mine]), [[7, "Zoro Roronoa", "one piece", true]]);
  assert.equal(found.loaded, 5000);
  assert.equal((await call("/api/market/1/search?q=a")).status, 400);
  assert.equal((await call("/api/market/abc/search?q=zoro")).status, 403);
});

test("infos du serveur : raretés, classements, boutique, récompenses et dieux pour les membres", { skip }, async () => {
  await call(`${G}/options/gacha`, "PUT", { xpMythic: 300 });
  await call(`${G}/options/krosmoz`, "PUT", { godIop: 40 });
  await call(`${G}/level-roles/7`, "PUT", { roleId: "201" });
  await call(`${G}/economy/items`, "POST", { kind: "wheel_spin", name: "Tours offerts", price: 50, amount: 3 });
  await call(`${G}/economy/items`, "POST", { kind: "wheel_spin", name: "Caché", price: 50, amount: 3, enabled: false });

  const { status, body } = await call("/api/info/1");
  assert.equal(status, 200);
  assert.equal(body.guild.name, "Mine");
  assert.equal(body.gacha.rarities.find((r: any) => r.key === "mythic").xp, 300);
  assert.equal(body.gacha.rules.rollsPerCooldown, 5);
  assert.equal(body.gacha.collectors[0].userId, "100");
  assert.ok(Array.isArray(body.gacha.value) && Array.isArray(body.gacha.trios));
  assert.deepEqual(body.gacha.tiers.map((t: any) => [t.key, t.values.Count]), [["bronze", 5], ["silver", 10], ["gold", 20], ["diamond", 35]]);
  assert.ok(Array.isArray(body.gacha.animeLeaders));
  const names = body.shop.items.map((i: any) => i.name);
  assert.ok(names.includes("Tours offerts") && !names.includes("Caché"));
  assert.ok(body.shop.currency.emoji);
  assert.ok(Array.isArray(body.shop.richest) && typeof body.shop.coins === "number" && typeof body.shop.holders === "number");
  assert.equal(body.shop.purchases, undefined); // les achats restent côté admin
  assert.deepEqual(body.levelRoles.find((r: any) => r.level === 7), { level: 7, name: "Membre", color: null });
  assert.equal(body.gods.godIop, 40);
  assert.equal(body.gods.changeDays, undefined);
  assert.equal(body.quests.periods[0].quests[0].progress, 4);
  assert.equal(body.quests.user, "42"); // l'avancée du membre connecté
  assert.equal((await call(`${G}/options/quests`, "PUT", { dailyCoins: -1 })).status, 400);
  assert.equal((await call(`${G}/options/quests`, "PUT", { dailyCoins: 80 })).body.dailyCoins, 80);

  assert.equal((await call("/api/info/abc")).status, 403);
  assert.equal((await realFetch(`${base}/api/info/1`)).status, 401);
  await call(`${G}/level-roles/7`, "DELETE");
});
