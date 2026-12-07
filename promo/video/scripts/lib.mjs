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
