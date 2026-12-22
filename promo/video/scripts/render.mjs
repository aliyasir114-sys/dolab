// Render the composition frame by frame into ffmpeg: out/dolab-promo-<lang>.silent.mp4 (1080x1920, 30 fps, no sound yet).
// mix.mjs then adds the voice and the music to make out/dolab-promo-<lang>.mp4.
import { mkdir } from "node:fs/promises";
import { spawn } from "node:child_process";
import path from "node:path";
import { OUT_DIR, isMain, openStage, videoName } from "./lib.mjs";
import { DURATION, FPS } from "../composition/timeline.js";

export async function render(lang) {
  await mkdir(OUT_DIR, { recursive: true });
  const out = path.join(OUT_DIR, `${videoName(lang)}.silent.mp4`);
  const ff = spawn("ffmpeg", ["-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow", "-r", String(FPS), "-movflags", "+faststart", "-an", out],
    { stdio: ["pipe", "inherit", "inherit"] });
  const done = new Promise((res, rej) => ff.on("close", (c) => (c === 0 ? res() : rej(new Error(`ffmpeg exited ${c}`)))));
  const stage = await openStage(lang);
  const total = DURATION * FPS;
  try {
    for (let i = 0; i < total; i++) {
      await stage.page.evaluate((t) => window.seek(t), i / FPS);
      const png = await stage.page.screenshot({ type: "png" });
      if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once("drain", r));
      if (i % 300 === 0) console.log(`${lang}: frame ${i}/${total}`);
    }
  } finally {
    ff.stdin.end();
    await stage.close();
  }
  await done;
  return out;
}

if (isMain(import.meta.url)) {
  const arg = process.argv[2] ?? "ar";
  for (const lang of arg === "all" ? ["ar", "en"] : arg.split(",")) console.log(await render(lang));
}
