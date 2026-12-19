import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";

import express from "express";

import { serveSite } from "../src/site.js";

let base = "";
let close = () => {};

before(async () => {
  const site = mkdtempSync(join(tmpdir(), "site-"));
  writeFileSync(join(site, "index.html"), "<html>app</html>");
  writeFileSync(join(site, "chunk-ABCD1234.js"), "export {};");

  const app = express();
  serveSite(app, site);
  const server = app.listen(0);
  await new Promise((resolve) => server.once("listening", resolve));
  base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  close = () => server.close();
});

after(() => close());

test("un ancien chunk absent répond 404, pas la page HTML", async () => {
  const response = await fetch(`${base}/chunk-GBM3XGYE.js`);
  assert.equal(response.status, 404);
});

test("les chunks existants sont servis en JavaScript, en cache long", async () => {
  const response = await fetch(`${base}/chunk-ABCD1234.js`);
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /javascript/);
  assert.match(response.headers.get("cache-control") ?? "", /immutable/);
});

test("les pages du site renvoient index.html, jamais mis en cache", async () => {
  for (const path of ["/", "/guilds/123/general"]) {
    const response = await fetch(`${base}${path}`);
    assert.equal(response.status, 200);
    assert.equal(await response.text(), "<html>app</html>");
    assert.equal(response.headers.get("cache-control"), "no-cache");
  }
});
