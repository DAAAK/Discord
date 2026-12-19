import { type Request, type Response, Router } from "express";

import { BotUnavailable, botJson } from "../../bot-api.js";
import { audit } from "../../db/audit.js";
import * as db from "../../db/playlists.js";
import { guildIdOf } from "./params.js";

/** Playlists du serveur (les mêmes que /playlist-* sur Discord) : /api/guilds/:guildId/playlists */
export const playlistsRouter = Router({ mergeParams: true });

const MAX_TRACKS = 500;

function cleanName(value: unknown): string | null {
  const name = typeof value === "string" ? value.trim() : "";
  return name && name.length <= 100 ? name : null;
}

/** Un morceau venu du site (résultat de recherche) : champs vérifiés et bornés. */
function cleanTrack(value: unknown): db.TrackInput | null {
  const track = (value ?? {}) as Record<string, unknown>;
  const title = typeof track.title === "string" ? track.title.trim().slice(0, 300) : "";
  const url = typeof track.url === "string" ? track.url.trim() : "";

  if (!title || !/^https:\/\/\S{1,500}$/.test(url)) return null;

  const text = (field: unknown) => (typeof field === "string" ? field.slice(0, 500) : null);
  const duration = Number.isInteger(track.duration) && (track.duration as number) >= 0 ? (track.duration as number) : null;

  return { title, url, uploader: text(track.uploader), duration, thumbnail: text(track.thumbnail) };
}

/** Erreur du bot (503 s'il ne répond pas), sinon les données. */
async function fromBot<T>(res: Response, path: string, query: Record<string, string>, timeoutMs: number) {
  try {
    const { status, body } = await botJson<T>(path, query, timeoutMs);
    if (status === 200) return body;
    res.status(status).json({ error: body.error ?? "Erreur du bot" });
  } catch (error) {
    if (!(error instanceof BotUnavailable)) throw error;
    res.status(503).json({ error: error.message });
  }
  return null;
}

/** Vérifie que la playlist :id est bien sur ce serveur. */
async function playlistOf(req: Request, res: Response): Promise<string | null> {
  const id = String(req.params.id);

  if (/^\d{1,18}$/.test(id) && (await db.playlistExists(guildIdOf(req), id))) return id;

  res.status(404).json({ error: "Playlist introuvable" });
  return null;
}

playlistsRouter.get("/", async (req, res) => {
  res.json(await db.listPlaylists(guildIdOf(req)));
});

playlistsRouter.post("/", async (req, res) => {
  const name = cleanName(req.body?.name);
  if (!name) return void res.status(400).json({ error: "Nom de 1 à 100 caractères" });

  const created = await db.createPlaylist(guildIdOf(req), req.session.user!.id, name);
  if (!created) return void res.status(409).json({ error: "Une playlist porte déjà ce nom" });

  await audit(req, guildIdOf(req), "playlist.create", { name });
  res.status(201).json(created);
});

playlistsRouter.patch("/:id", async (req, res) => {
  const name = cleanName(req.body?.name);
  if (!name) return void res.status(400).json({ error: "Nom de 1 à 100 caractères" });

  const result = await db.renamePlaylist(guildIdOf(req), String(req.params.id), name);
  if (result === "missing") return void res.status(404).json({ error: "Playlist introuvable" });
  if (result === "taken") return void res.status(409).json({ error: "Une playlist porte déjà ce nom" });

  await audit(req, guildIdOf(req), "playlist.rename", { id: req.params.id, name });
  res.json({ ok: true });
});

playlistsRouter.delete("/:id", async (req, res) => {
  if (!(await db.deletePlaylist(guildIdOf(req), String(req.params.id)))) {
    return void res.status(404).json({ error: "Playlist introuvable" });
  }

  await audit(req, guildIdOf(req), "playlist.delete", { id: req.params.id });
  res.status(204).end();
});

playlistsRouter.get("/:id/tracks", async (req, res) => {
  const id = await playlistOf(req, res);
  if (id) res.json(await db.getTracks(id));
});

playlistsRouter.post("/:id/tracks", async (req, res) => {
  const id = await playlistOf(req, res);
  if (!id) return;

  const track = cleanTrack(req.body);
  if (!track) return void res.status(400).json({ error: "Morceau invalide (titre et lien https)" });
  if ((await db.getTracks(id)).length >= MAX_TRACKS) {
    return void res.status(400).json({ error: `${MAX_TRACKS} morceaux maximum par playlist` });
  }

  await db.addTracks(id, [track]);
  await audit(req, guildIdOf(req), "playlist.track_add", { id, title: track.title });
  res.status(201).json(await db.getTracks(id));
});

playlistsRouter.delete("/:id/tracks/:trackId", async (req, res) => {
  const id = await playlistOf(req, res);
  if (!id) return;

  if (!(await db.removeTrack(id, String(req.params.trackId)))) {
    return void res.status(404).json({ error: "Morceau introuvable" });
  }

  await audit(req, guildIdOf(req), "playlist.track_remove", { id, trackId: req.params.trackId });
  res.json(await db.getTracks(id));
});

playlistsRouter.put("/:id/order", async (req, res) => {
  const id = await playlistOf(req, res);
  if (!id) return;

  const order = req.body?.trackIds;
  if (!Array.isArray(order) || !order.every((value) => typeof value === "string" && /^\d{1,18}$/.test(value))) {
    return void res.status(400).json({ error: "trackIds : liste des IDs des morceaux" });
  }

  if (!(await db.reorderTracks(id, order))) {
    return void res.status(400).json({ error: "La liste ne correspond pas aux morceaux de la playlist" });
  }

  res.json(await db.getTracks(id));
});

/** Importe une playlist YouTube (lue par le bot) à la fin de celle-ci. */
playlistsRouter.post("/:id/import", async (req, res) => {
  const id = await playlistOf(req, res);
  if (!id) return;

  const url = typeof req.body?.url === "string" ? req.body.url.trim() : "";
  if (!/^https:\/\/\S+$/.test(url)) return void res.status(400).json({ error: "Lien de playlist invalide" });

  const found = await fromBot<{ title: string; tracks: unknown[] }>(res, "/music/playlist", { url }, 120_000);
  if (!found) return;

  const room = MAX_TRACKS - (await db.getTracks(id)).length;
  const tracks = found.tracks.map(cleanTrack).filter((track) => track !== null).slice(0, Math.max(0, room));
  const added = await db.addTracks(id, tracks);

  await audit(req, guildIdOf(req), "playlist.import", { id, url, added });
  res.json({ added, skipped: found.tracks.length - added, source: found.title, tracks: await db.getTracks(id) });
});

/** Recherche de morceaux (YouTube, sinon SoundCloud) par le bot. */
export async function searchMusic(req: Request, res: Response) {
  const query = String(req.query.q ?? "").trim().slice(0, 200);
  if (!query) return void res.status(400).json({ error: "Recherche vide" });

  const found = await fromBot<{ tracks: unknown[] }>(res, "/music/search", { q: query }, 30_000);
  if (found) res.json(found.tracks);
}
