// Cut the wardrobe's item photos out of the images Ali supplied (assets/supplied/, see CREDITS.md):
// each manifest entry names a source image and a 4:5 crop; output is a 1080x1350 JPEG in assets/photos/.
import { mkdir } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { PHOTOS_DIR, ROOT, isMain, readManifest } from "./lib.mjs";

export const SUPPLIED_DIR = path.join(ROOT, "assets", "supplied");

export async function makePhotos() {
  await mkdir(PHOTOS_DIR, { recursive: true });
  for (const e of await readManifest()) {
    const [x, y, w, h] = e.crop;
    execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", path.join(SUPPLIED_DIR, e.source),
      "-vf", `crop=${w}:${h}:${x}:${y},scale=1080:1350:flags=lanczos,unsharp=5:5:0.6`, "-q:v", "3", path.join(PHOTOS_DIR, e.file)]);
  }
}

if (isMain(import.meta.url)) await makePhotos();
