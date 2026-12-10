// Record the narration with ElevenLabs: assets/voice/<lang>/<id>.wav (silence trimmed) and timing.json.
// A line is sent again only when its text, voice or model changed (hash in <id>.json), so credits are not spent twice.
// The key: ELEVENLABS_API_KEY, or none when a network proxy adds the xi-api-key header (the cloud environment does).
// Run with NODE_USE_ENV_PROXY=1 behind an HTTPS proxy (Node >= 22.21 fetch reads HTTPS_PROXY only then).
import { mkdir, readFile, writeFile, access } from "node:fs/promises";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { ROOT, isMain } from "./lib.mjs";
import { NARRATION, VOICES, VOICE_MODEL } from "../composition/narration.js";

export const VOICE_DIR = path.join(ROOT, "assets", "voice");
const exists = (f) => access(f).then(() => true, () => false);

async function tts(text, v, lang) {
  const headers = { "Content-Type": "application/json", Accept: "audio/mpeg" };
  if (process.env.ELEVENLABS_API_KEY) headers["xi-api-key"] = process.env.ELEVENLABS_API_KEY;
  for (let attempt = 1; ; attempt++) {
    const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${v.id}?output_format=mp3_44100_128`, {
      method: "POST", headers,
      body: JSON.stringify({ text, model_id: VOICE_MODEL, language_code: lang, voice_settings: { stability: v.stability ?? 0.5, similarity_boost: 0.8 } }),
    });
    if (r.ok) return Buffer.from(await r.arrayBuffer());
    const body = await r.text();
    if (attempt >= 3 || (r.status < 500 && r.status !== 429)) throw new Error(`ElevenLabs ${r.status}: ${body.slice(0, 300)}`);
    await new Promise((res) => setTimeout(res, 2000 * attempt));
  }
}

export const duration = (f) => Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).toString().trim());

/** Trim leading and trailing silence, apply the voice's tempo; 48 kHz stereo WAV. */
function trim(src, dst, tempo = 1) {
  const edge = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05";
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", src, "-af", `${edge},areverse,${edge},areverse${tempo !== 1 ? `,atempo=${tempo}` : ""}`, "-ar", "48000", "-ac", "2", dst]);
}

export async function voice(lang) {
  const lines = NARRATION[lang];
  if (!lines?.length) throw new Error(`no narration for ${lang}`);
  const dir = path.join(VOICE_DIR, lang);
  await mkdir(dir, { recursive: true });
  const timing = {};
  for (const l of lines) {
    const v = VOICES[l.speaker], say = (v.tag ? `${v.tag} ` : "") + (l.say ?? l.text);
    const hash = createHash("sha256").update(JSON.stringify([say, v.id, v.stability ?? 0.5, VOICE_MODEL])).digest("hex").slice(0, 16);
    const mp3 = path.join(dir, `${l.id}.mp3`), wav = path.join(dir, `${l.id}.wav`), meta = path.join(dir, `${l.id}.json`);
    const old = (await exists(meta)) ? JSON.parse(await readFile(meta, "utf8")) : null;
    if (old?.hash !== hash || !(await exists(mp3))) {
      console.log(`${lang}: recording ${l.id} (${v.name})`);
      await writeFile(mp3, await tts(say, v, lang));
      await writeFile(meta, JSON.stringify({ hash, voice: v.name, say }, null, 2));
    }
    trim(mp3, wav, v.tempo ?? 1);
    timing[l.id] = Math.round(duration(wav) * 1000) / 1000;
  }
  await writeFile(path.join(dir, "timing.json"), JSON.stringify(timing, null, 2) + "\n");
  return timing;
}

if (isMain(import.meta.url)) {
  const lang = process.argv[2] ?? "ar";
  const timing = await voice(lang);
  const lines = NARRATION[lang];
  for (const l of lines) console.log(`${l.id.padEnd(10)} ${l.speaker} ${String(l.at).padStart(5)} → ${(l.at + timing[l.id]).toFixed(2)}  (${timing[l.id]}s)`);
}
