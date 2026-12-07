// Render the drawn garments (assets/garments.mjs) to JPEGs in assets/photos/.
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { PHOTOS_DIR, isMain, launchChromium, readManifest } from "./lib.mjs";
import { GARMENTS } from "../assets/garments.mjs";


export async function drawPhotos() {
  await mkdir(PHOTOS_DIR, { recursive: true });
  const browser = await launchChromium();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const e of await readManifest()) {
    await page.setContent(`<html><body style="margin:0">${GARMENTS[e.garment]()}</body></html>`);
    await page.screenshot({ path: path.join(PHOTOS_DIR, e.file), type: "jpeg", quality: 90 });
  }
  await browser.close();
}

if (isMain(import.meta.url)) await drawPhotos();
