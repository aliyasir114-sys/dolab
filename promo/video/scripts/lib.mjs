// Shared paths and helpers for the promo video pipeline (notice #118).
import { readFile } from "node:fs/promises";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

/** True when the module at `url` is the script node was started with (works with spaces and non-ASCII paths). */
export const isMain = (url, argv1 = process.argv[1]) => Boolean(argv1) && url === pathToFileURL(argv1).href;

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
export const REPO = path.resolve(ROOT, "..", "..");
export const PHOTOS_DIR = path.join(ROOT, "assets", "photos");
export const SHOTS_DIR = path.join(ROOT, "shots");
export const OUT_DIR = path.join(ROOT, "out");

export async function readManifest() {
  return JSON.parse(await readFile(path.join(ROOT, "assets", "photos.json"), "utf8"));
}

export const API = process.env.DOLAB_API ?? "http://localhost:8000/v1";
export const WEB = process.env.DOLAB_WEB ?? "http://localhost:3000";
// Demo accounts on the local demo stack only (test data, docs/ops/demo.md).
export const ACCOUNTS = {
  ar: { email: "demo-ar@dolab.test", password: "promo-demo-ar-2026" },
  en: { email: "demo-en@dolab.test", password: "promo-demo-en-2026" },
};

/** Call the API. `json` sends JSON, `form` sends a FormData; throws on a non-2xx answer. */
export async function api(p, { token, method = "GET", json, form, ok = [] } = {}) {
  const headers = {};
  if (token) headers.authorization = `Bearer ${token}`;
  let body;
  if (json !== undefined) { headers["content-type"] = "application/json"; body = JSON.stringify(json); }
  if (form) body = form;
  const res = await fetch(API + p, { method, headers, body });
  if (!res.ok && !ok.includes(res.status)) throw new Error(`${method} ${p} → ${res.status} ${await res.text()}`);
  const text = await res.text();
  return { status: res.status, data: text ? JSON.parse(text) : null };
}

export async function apiUp() {
  try { return (await fetch(API.replace(/\/v1$/, "") + "/health")).ok; } catch { return false; }
}

// Screens captured from the live site, in the order the scenes use them.
export const SHOT_NAMES = ["wardrobe-all", "wardrobe-laundry", "wardrobe-stored", "new-empty", "new-filled", "new-photo", "item", "item-worn", "dashboard"];

/** Serve the repository over HTTP (the composition loads fonts from apps/web/public/fonts). */
export async function serveStatic(port = 4173) {
  const http = await import("node:http");
  const { readFile: rf } = await import("node:fs/promises");
  const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
  const server = http.createServer(async (req, res) => {
    const rel = decodeURIComponent(new URL(req.url, "http://x").pathname);
    const file = path.join(REPO, rel);
    if (!file.startsWith(REPO + path.sep)) { res.writeHead(403).end(); return; }
    try {
      const body = await rf(file);
      res.writeHead(200, { "content-type": types[path.extname(file)] ?? "application/octet-stream" }).end(body);
    } catch { res.writeHead(404).end(); }
  });
  await new Promise((r) => server.listen(port, "127.0.0.1", r));
  return { url: `http://127.0.0.1:${port}`, close: () => new Promise((r) => server.close(r)) };
}

/** Chromium from Playwright: promo/video/node_modules (npm install), else a global install on NODE_PATH. */
export async function launchChromium() {
  const { createRequire } = await import("node:module");
  return createRequire(import.meta.url)("playwright").chromium.launch();
}

/** Which cut to build: the drawn one (default) or the photo one from Gemini's stills (PROMO_CUT=photo). */
export const CUT = process.env.PROMO_CUT === "photo" ? "photo" : "";
/** File name of a video, without extension: dolab-promo-ar or dolab-promo-ar-photo. */
export const videoName = (lang, cut = CUT) => `dolab-promo-${lang}${cut ? `-${cut}` : ""}`;

/** A 1080x1920 page with the composition loaded and ready to seek. */
export async function openStage(lang, { port = 4173 + Math.floor(Math.random() * 500), cut = CUT } = {}) {
  const srv = await serveStatic(port);
  const browser = await launchChromium();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto(`${srv.url}/promo/video/composition/index.html?lang=${lang}${cut ? `&cut=${cut}` : ""}`);
  await page.evaluate(() => window.ready);
  return { page, close: async () => { await browser.close(); await srv.close(); } };
}

/** True when every pixel of the PNG is a grey (max channel spread <= tol). Uses ffmpeg to decode. */
export async function greyOnly(png, tol = 6) {
  const { spawn } = await import("node:child_process");
  const raw = await new Promise((resolve, reject) => {
    const ff = spawn("ffmpeg", ["-loglevel", "error", "-i", "pipe:0", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]);
    const out = [];
    ff.stdout.on("data", (d) => out.push(d));
    ff.on("error", reject);
    ff.on("close", (c) => (c === 0 ? resolve(Buffer.concat(out)) : reject(new Error(`ffmpeg ${c}`))));
    ff.stdin.end(png);
  });
  let worst = 0;
  for (let i = 0; i < raw.length; i += 3) {
    const r = raw[i], g = raw[i + 1], b = raw[i + 2];
    worst = Math.max(worst, Math.abs(r - g), Math.abs(g - b), Math.abs(r - b));
  }
  return { ok: worst <= tol, worst };
}

/**
 * A decoded video frame is grey. H.264 in yuv420p rings at sharp white-on-black edges, tinting a few pixels
 * by a few levels; so a frame passes when at most `share` of its pixels are past `tol` and none past `max`.
 * Real colour (a photo left in colour, a coloured element) fails one or the other by far.
 * The strict check, before encoding, is greyOnly on the stage itself.
 */
export async function greyFrame(png, { tol = 10, share = 0.001, max = 32 } = {}) {
  const { spawn } = await import("node:child_process");
  const raw = await new Promise((resolve, reject) => {
    const ff = spawn("ffmpeg", ["-loglevel", "error", "-i", "pipe:0", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]);
    const out = [];
    ff.stdout.on("data", (d) => out.push(d));
    ff.on("error", reject);
    ff.on("close", (c) => (c === 0 ? resolve(Buffer.concat(out)) : reject(new Error(`ffmpeg ${c}`))));
    ff.stdin.end(png);
  });
  let worst = 0, over = 0;
  for (let i = 0; i < raw.length; i += 3) {
    const r = raw[i], g = raw[i + 1], b = raw[i + 2];
    const sp = Math.max(Math.abs(r - g), Math.abs(g - b), Math.abs(r - b));
    if (sp > worst) worst = sp;
    if (sp > tol) over++;
  }
  const pixels = raw.length / 3;
  return { ok: worst <= max && over / pixels <= share, worst, over, share: over / pixels };
}

/** Text boxes on the stage: every visible element holding its own text. */
export async function textBoxes(page) {
  return page.evaluate(() => {
    const out = [];
    for (const el of document.querySelectorAll("#stage *")) {
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      if (!own) continue;
      let o = 1; for (let e = el; e; e = e.parentElement) o *= Number(getComputedStyle(e).opacity);
      if (o < 0.05) continue;
      const r = el.getBoundingClientRect();
      out.push({ text: el.textContent.trim().slice(0, 30), top: r.top, bottom: r.bottom });
    }
    return out;
  });
}

/** ffprobe a video: { width, height, r_frame_rate, codec_name, pix_fmt, nb_frames, duration, audio }. */
export async function probe(file) {
  const { execFile } = await import("node:child_process");
  const out = await new Promise((res, rej) => execFile("ffprobe", ["-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", file], (e, o) => (e ? rej(e) : res(o))));
  const j = JSON.parse(out);
  const v = j.streams.find((s) => s.codec_type === "video");
  return { width: v.width, height: v.height, r_frame_rate: v.r_frame_rate, codec_name: v.codec_name, pix_fmt: v.pix_fmt,
    nb_frames: Number(v.nb_read_frames ?? v.nb_frames), duration: Number(j.format.duration), audio: j.streams.some((s) => s.codec_type === "audio"),
    audioStream: j.streams.find((s) => s.codec_type === "audio") ?? null };
}

/** Integrated loudness (LUFS) and true peak (dBTP) of a file's audio, over [from, to) seconds or the whole. */
export async function loudness(file, from = 0, to = null) {
  const { execFile } = await import("node:child_process");
  const args = ["-hide_banner", "-nostats", "-ss", String(from), ...(to ? ["-t", String(to - from)] : []), "-i", file, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"];
  const err = await new Promise((res, rej) => execFile("ffmpeg", args, { maxBuffer: 64 << 20 }, (e, _o, se) => (e ? rej(e) : res(se))));
  const sum = err.slice(err.lastIndexOf("Summary:"));
  return { I: Number(sum.match(/I:\s+(-?[\d.]+|-inf) LUFS/)[1]), peak: Number(sum.match(/Peak:\s+(-?[\d.]+|-inf) dBFS/)?.[1] ?? NaN) };
}

/** One frame of a video at time t, as PNG bytes. */
export async function frameAt(file, t) {
  const { execFile } = await import("node:child_process");
  return new Promise((res, rej) => execFile("ffmpeg", ["-loglevel", "error", "-ss", String(t), "-i", file, "-frames:v", "1", "-f", "image2", "-c:v", "png", "pipe:1"],
    { encoding: "buffer", maxBuffer: 64 << 20 }, (e, o) => (e ? rej(e) : res(o))));
}
