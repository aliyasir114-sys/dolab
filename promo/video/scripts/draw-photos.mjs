// Render the drawn garments (assets/garments.mjs) to JPEGs in assets/photos/.
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { createRequire } from "node:module";
import { PHOTOS_DIR, readManifest } from "./lib.mjs";
import { GARMENTS } from "../assets/garments.mjs";

const { chromium } = createRequire(import.meta.url)("playwright");

export async function drawPhotos() {
  await mkdir(PHOTOS_DIR, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const e of await readManifest()) {
    await page.setContent(`<html><body style="margin:0">${GARMENTS[e.garment]()}</body></html>`);
    await page.screenshot({ path: path.join(PHOTOS_DIR, e.file), type: "jpeg", quality: 90 });
  }
  await browser.close();
}

if (import.meta.url === `file://${process.argv[1]}`) await drawPhotos();
