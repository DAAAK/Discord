// Vérifie que chaque texte traduit du site a sa version anglaise dans src/app/core/i18n.en.ts.
// Usage : npm run check:i18n
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const root = new URL('../src/app/', import.meta.url).pathname;
const english = readFileSync(join(root, 'core/i18n.en.ts'), 'utf-8');

function files(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.(ts|html)$/.test(name) && !name.startsWith('i18n') ? [path] : [];
  });
}

const literal = String.raw`(?:'((?:[^'\\\n]|\\.)+)'|"([^"\n]+)")`;
const patterns = [
  new RegExp(`${literal}\\s*\\|\\s*t\\b`, 'g'), // 'texte' | t
  new RegExp(`i18n\\.t\\(\\s*${literal}`, 'g'), // this.i18n.t('texte')
  new RegExp(`\\?\\s*${literal}\\s*:\\s*${literal}\\s*\\)\\s*\\|\\s*t\\b`, 'g'), // (x ? 'a' : 'b') | t
  new RegExp(`\\b(?:label|hint|title|text):\\s*${literal}`, 'g'), // onglets, contenu, messages
  new RegExp(`'[a-z_]+\\.[a-z_]+':\\s*${literal}`, 'g'), // libellés de l'historique
];

const keys = new Set();
for (const file of files(root)) {
  const source = readFileSync(file, 'utf-8');
  for (const pattern of patterns) {
    for (const match of source.matchAll(pattern)) {
      match.slice(1).filter(Boolean).forEach((text) => keys.add(text.replace(/\\'/g, "'")));
    }
  }
}

const quoted = (text) => english.includes(`'${text.replace(/'/g, "\\'")}'`) || english.includes(`"${text}"`);
const missing = [...keys].filter((text) => !quoted(text) && /[A-Za-zÀ-ÿ]/.test(text) && !/^(\{|\/|#)/.test(text));

if (missing.length) {
  console.error(`❌ ${missing.length} texte(s) sans traduction anglaise (src/app/core/i18n.en.ts) :`);
  missing.forEach((text) => console.error(`   ${text}`));
  process.exit(1);
}
console.log(`✅ ${keys.size} textes traduits.`);
