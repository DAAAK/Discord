import assert from "node:assert/strict";
import { test } from "node:test";

import { catalog, permissionBits, requiredPermissions } from "../src/catalog.js";
import { CONTENT_KINDS } from "../src/content-kinds.js";
import { OPTION_RULES, validateOptions } from "../src/options-schema.js";

test("options : valeurs valides gardées, inconnues ignorées", () => {
  const result = validateOptions("xp", { xpPerMessage: 15, ignoredChannels: ["10"], unknown: 1 });
  assert.deepEqual(result, { xpPerMessage: 15, ignoredChannels: ["10"] });
});

test("options : valeurs hors limites refusées", () => {
  assert.equal(typeof validateOptions("xp", { xpPerMessage: -3 }), "string");
  assert.equal(typeof validateOptions("xp", { cooldownSeconds: 1.5 }), "string");
  assert.equal(typeof validateOptions("xp", { ignoredChannels: ["pas-un-id"] }), "string");
  assert.equal(typeof validateOptions("welcome", { sendImage: "oui" }), "string");
});

test("chaque option réglable a une valeur par défaut dans le catalogue", () => {
  for (const [module, rules] of Object.entries(OPTION_RULES)) {
    for (const name of Object.keys(rules)) {
      assert.ok(name in catalog.options[module], `${module}.${name}`);
    }
  }
});

test("GIF : URL http(s) obligatoire", () => {
  assert.equal(typeof CONTENT_KINDS.gifs.validate({ name: "a", url: "ftp://x" }, false), "string");
  assert.deepEqual(CONTENT_KINDS.gifs.validate({ name: " a ", url: "https://x" }, false), { name: "a", url: "https://x" });
});

test("aide : le / initial est retiré", () => {
  assert.deepEqual(CONTENT_KINDS.help.validate({ name: "/rank", description: "Ton rang" }, false), {
    name: "rank",
    description: "Ton rang",
  });
});

test("streamer : ID Discord et pseudo Twitch vérifiés", () => {
  assert.equal(typeof CONTENT_KINDS.streamers.validate({ userId: "12", twitchUsername: "abc" }, false), "string");
  assert.deepEqual(CONTENT_KINDS.streamers.validate({ userId: "123456789012345678", twitchUsername: "Alice_TV" }, false), {
    userId: "123456789012345678",
    twitchUsername: "alice_tv",
  });
});

test("webtoon : statut connu obligatoire", () => {
  assert.equal(typeof CONTENT_KINDS.webtoons.validate({ name: "S", chapter: 1, status: "Lu" }, false), "string");
});

test("permissions : base + modules, sans doublon", () => {
  const names = requiredPermissions(["moderation", "music"]);
  assert.equal(new Set(names).size, names.length);
  assert.ok(names.includes("ban_members") && names.includes("connect"));
  assert.equal(permissionBits(["ban_members"]), 1n << 2n);
});
