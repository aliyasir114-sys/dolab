// Shared paths and helpers for the promo video pipeline (notice #118).
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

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

/** A 1080x1920 page with the composition loaded and ready to seek. */
export async function openStage(lang, { port = 4173 + Math.floor(Math.random() * 500) } = {}) {
  const { createRequire } = await import("node:module");
  const { chromium } = createRequire(import.meta.url)("playwright");
  const srv = await serveStatic(port);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto(`${srv.url}/promo/video/composition/index.html?lang=${lang}`);
  await page.evaluate(() => window.ready);
  return { page, close: async () => { await browser.close(); await srv.close(); } };
}
