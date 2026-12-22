// Check a rendered video against the spec and write a 3x3 contact sheet (one frame per scene).
import path from "node:path";
import { execFileSync } from "node:child_process";
import { OUT_DIR, frameAt, greyFrame, isMain, loudness, probe, videoName } from "./lib.mjs";
import { SCENES } from "../composition/timeline.js";

export async function check(lang) {
  const file = path.join(OUT_DIR, `${videoName(lang)}.mp4`);
  const p = await probe(file);
  const problems = [];
  if (p.width !== 1080 || p.height !== 1920) problems.push(`size ${p.width}x${p.height}`);
  if (p.r_frame_rate !== "30/1") problems.push(`fps ${p.r_frame_rate}`);
  if (p.nb_frames !== 2700 || Math.abs(p.duration - 90) > 0.04) problems.push(`${p.nb_frames} frames, ${p.duration}s`);
  if (p.codec_name !== "h264" || p.pix_fmt !== "yuv420p") problems.push(`${p.codec_name}/${p.pix_fmt}`);
  if (p.audioStream?.codec_name !== "aac") problems.push("no AAC audio");
  else { const l = await loudness(file); if (Math.abs(l.I + 14) > 1.5 || l.peak > -0.5) problems.push(`loudness ${l.I} LUFS, peak ${l.peak}`); }
  for (const t of [86.5, 89.2]) { const g = await greyFrame(await frameAt(file, t)); if (!g.ok) problems.push(`colour at ${t}s (worst ${g.worst}, ${g.over} px)`); }
  const mids = SCENES.map((s) => (s.start + s.end) / 2);
  const sheet = path.join(OUT_DIR, `contact-${videoName(lang).replace("dolab-promo-", "")}.png`);
  const sel = mids.map((t) => `between(t\\,${t - 0.02}\\,${t + 0.02})`).join("+");
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", file, "-vf", `select='${sel}',scale=360:640,tile=3x3`, "-frames:v", "1", "-fps_mode", "vfr", sheet]);
  return { file, problems, sheet };
}

if (isMain(import.meta.url)) {
  const arg = process.argv[2] ?? "ar";
  let bad = 0;
  for (const lang of arg === "all" ? ["ar", "en"] : arg.split(",")) {
    const r = await check(lang);
    console.log(`${lang}: ${r.problems.length ? "FAIL " + r.problems.join("; ") : "ok"} · ${r.sheet}`);
    bad += r.problems.length;
  }
  process.exitCode = bad ? 1 : 0;
}
