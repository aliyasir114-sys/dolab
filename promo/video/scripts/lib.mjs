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
