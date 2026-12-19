import express, { type Express } from "express";

// Fichiers compilés par Angular : leur nom contient une empreinte (chunk-GBM3XGYE.js), ils ne changent jamais.
const HASHED = /-[A-Z0-9]{8}\.(js|css)$/;

/**
 * Sert le site Angular compilé.
 * - index.html n'est jamais mis en cache : après un déploiement, le navigateur charge la nouvelle version.
 * - Un fichier absent (ancien chunk d'avant le déploiement) répond 404, pas index.html : sinon le
 *   navigateur reçoit du HTML à la place du JavaScript (« MIME type text/html »).
 * - Les autres adresses sans extension (/guilds/123/general) renvoient index.html : c'est Angular qui route.
 */
export function serveSite(app: Express, site: string): void {
  app.use(
    express.static(site, {
      setHeaders: (res, path) => {
        if (path.endsWith(".html")) res.setHeader("Cache-Control", "no-cache");
        else if (HASHED.test(path)) res.setHeader("Cache-Control", "public, max-age=31536000, immutable");
      },
    }),
  );
  app.get(/^(?!\/api)[^.]*$/, (_req, res) => {
    res.setHeader("Cache-Control", "no-cache");
    res.sendFile(`${site}/index.html`);
  });
}
