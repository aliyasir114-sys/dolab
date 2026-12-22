// Put the sound on the video: the narration at its times, the music ducked under it, normalised to -14 LUFS.
// In: out/dolab-promo-<lang>.silent.mp4 (render.mjs), assets/voice/<lang>/*.wav (voice.mjs), out/music.wav (music.mjs).
// Out: out/dolab-promo-<lang>.mp4. A limiter at -3 dBFS after loudnorm leaves room for the AAC encoder, which adds about 1.3 dB of true peak.
import { access } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { OUT_DIR, isMain, videoName } from "./lib.mjs";
import { NARRATION } from "../composition/narration.js";
import { DURATION } from "../composition/timeline.js";
import { VOICE_DIR } from "./voice.mjs";
import { music } from "./music.mjs";

export const MUSIC_GAIN = 0.24; // the bed's level before ducking (the music sits near -14 LUFS on its own)

export async function mix(lang) {
  const silent = path.join(OUT_DIR, `${videoName(lang)}.silent.mp4`);
  const out = path.join(OUT_DIR, `${videoName(lang)}.mp4`);
  const lines = NARRATION[lang];
  const wavs = lines.map((l) => path.join(VOICE_DIR, lang, `${l.id}.wav`));
  for (const f of [silent, ...wavs]) await access(f).catch(() => { throw new Error(`missing ${f}: run render.mjs and voice.mjs first`); });
  const bed = await music();

  const inputs = ["-i", silent, "-i", bed, ...wavs.flatMap((w) => ["-i", w])];
  const placed = lines.map((l, i) => { const ms = Math.round(l.at * 1000); return `[${i + 2}:a]adelay=${ms}|${ms}[v${i}]`; });
  const graph = [
    ...placed,
    `${lines.map((_, i) => `[v${i}]`).join("")}amix=inputs=${lines.length}:normalize=0:duration=longest,apad=whole_dur=${DURATION},asplit=2[vo][key]`,
    `[1:a]volume=${MUSIC_GAIN}[bed]`,
    `[bed][key]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=400:makeup=1[duck]`,
    `[vo][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.7:attack=2:release=60:level=disabled,atrim=0:${DURATION}[a]`,
  ].join(";");
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", ...inputs, "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-t", String(DURATION), "-movflags", "+faststart", out]);
  return out;
}

if (isMain(import.meta.url)) {
  const arg = process.argv[2] ?? "ar";
  for (const lang of arg === "all" ? ["ar", "en"] : arg.split(",")) console.log(await mix(lang));
}
