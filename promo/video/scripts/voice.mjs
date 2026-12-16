// Record the dialogue with ElevenLabs: assets/voice/<lang>/<id>.wav (silence trimmed), timing.json and envelope.json.
// A voice is sent again only when its words, voice or model changed (hash in <file>.json), so credits are not spent twice.
// A chorus line (several characters at once) is recorded once per voice as <id>-<character>.* and mixed into <id>.wav.
// envelope.json: how loud each voice is, 30 values a second, 0..1, for the characters' mouths.
// The key: ELEVENLABS_API_KEY, or none when a network proxy adds the xi-api-key header (the cloud environment does).
// Run with NODE_USE_ENV_PROXY=1 behind an HTTPS proxy (Node >= 22.21 fetch reads HTTPS_PROXY only then).
import { mkdir, readFile, writeFile, access } from "node:fs/promises";
import { createHash } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";
import path from "node:path";
import { ROOT, isMain } from "./lib.mjs";
import { CHORUS, NARRATION, VOICES, VOICE_MODEL, partsOf, sayFor } from "../composition/narration.js";
import { FPS } from "../composition/timeline.js";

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

/**
 * Drop a quiet tail: when the take ends in half a second or more under -35 dB (a breath, a click), cut it 0.12 s into
 * that quiet and fade out, so the line's time is the time it is heard.
 */
function cutTail(wav) {
  const err = spawnSync("ffmpeg", ["-hide_banner", "-i", wav, "-af", "silencedetect=n=-35dB:d=0.5", "-f", "null", "-"]).stderr.toString();
  const starts = [...err.matchAll(/silence_start: ([\d.]+)/g)].map((m) => Number(m[1]));
  const ends = [...err.matchAll(/silence_end: ([\d.]+)/g)].map((m) => Number(m[1]));
  const d = duration(wav), s = starts.at(-1);
  if (s == null || s < 0.3 || (ends.length === starts.length && ends.at(-1) < d - 0.1)) return;
  const tmp = wav.replace(/\.wav$/, ".tail.wav"), to = s + 0.12;
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", wav, "-af", `atrim=0:${to},afade=t=out:st=${to - 0.1}:d=0.1`, tmp]);
  execFileSync("mv", [tmp, wav]);
}

/** Several trimmed takes started together, as one WAV. */
function chorus(srcs, dst) {
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", ...srcs.flatMap((s) => ["-i", s]), "-filter_complex",
    `amix=inputs=${srcs.length}:duration=longest:normalize=0,volume=0.75`, "-ar", "48000", "-ac", "2", dst]);
}

/**
 * Loudness per video frame, 0..1: RMS in dB over each 1/fps window, scaled from 26 dB under the line's loud frames
 * (its 90th percentile) up to them, then held a little so the mouth closes slower than it opens.
 */
export function envelopeOf(samples, rate = 48000, fps = FPS) {
  const n = Math.ceil(samples.length / (rate / fps)), db = new Float64Array(n);
  for (let f = 0; f < n; f++) {
    const a = Math.round((f * rate) / fps), b = Math.min(samples.length, Math.round(((f + 1) * rate) / fps));
    let s = 0;
    for (let i = a; i < b; i++) s += samples[i] * samples[i];
    db[f] = 10 * Math.log10(s / Math.max(1, b - a) + 1e-12);
  }
  const loud = [...db].sort((x, y) => x - y)[Math.floor(0.9 * (n - 1))] ?? -20;
  const floor = loud - 26;
  const out = [];
  let held = 0;
  for (let f = 0; f < n; f++) {
    const x = Math.min(1, Math.max(0, (db[f] - floor) / (loud - floor)));
    held = Math.max(x, held * 0.55);
    out.push(Math.round(held * 100) / 100);
  }
  return out;
}

/** A WAV's samples as mono floats. */
function samplesOf(wav) {
  const raw = execFileSync("ffmpeg", ["-loglevel", "error", "-i", wav, "-f", "f32le", "-ac", "1", "-ar", "48000", "pipe:1"], { maxBuffer: 1 << 28 });
  return new Float32Array(raw.buffer, raw.byteOffset, raw.length / 4);
}

/** Record (or reuse) one voice reading one line: <base>.mp3 + <base>.json, trimmed to <base>.wav. */
async function take(dir, base, line, who, lang) {
  const v = VOICES[who], say = sayFor(line, v);
  const hash = createHash("sha256").update(JSON.stringify([say, v.id, v.stability ?? 0.5, VOICE_MODEL])).digest("hex").slice(0, 16);
  const mp3 = path.join(dir, `${base}.mp3`), wav = path.join(dir, `${base}.wav`), meta = path.join(dir, `${base}.json`);
  const old = (await exists(meta)) ? JSON.parse(await readFile(meta, "utf8")) : null;
  if (old?.hash !== hash || !(await exists(mp3))) {
    console.log(`${lang}: recording ${base} (${v.name})`);
    await writeFile(mp3, await tts(say, v, lang));
    await writeFile(meta, JSON.stringify({ hash, voice: v.name, say }, null, 2));
  }
  trim(mp3, wav, v.tempo ?? 1);
  cutTail(wav);
  return wav;
}

export async function voice(lang) {
  const lines = NARRATION[lang];
  if (!lines?.length) throw new Error(`no narration for ${lang}`);
  const dir = path.join(VOICE_DIR, lang);
  await mkdir(dir, { recursive: true });
  const timing = {}, envelope = {};
  for (const l of lines) {
    const wav = path.join(dir, `${l.id}.wav`);
    if (CHORUS[l.speaker]) {
      const parts = [];
      for (const who of partsOf(l.speaker)) {
        const w = await take(dir, `${l.id}-${who}`, l, who, lang);
        envelope[`${l.id}-${who}`] = envelopeOf(samplesOf(w));
        parts.push(w);
      }
      chorus(parts, wav);
    } else await take(dir, l.id, l, l.speaker, lang);
    envelope[l.id] = envelopeOf(samplesOf(wav));
    timing[l.id] = Math.round(duration(wav) * 1000) / 1000;
  }
  await writeFile(path.join(dir, "timing.json"), JSON.stringify(timing, null, 2) + "\n");
  await writeFile(path.join(dir, "envelope.json"), JSON.stringify(envelope) + "\n");
  return timing;
}

if (isMain(import.meta.url)) {
  const lang = process.argv[2] ?? "ar";
  const timing = await voice(lang);
  for (const l of NARRATION[lang]) console.log(`${l.id.padEnd(12)} ${l.speaker.padEnd(7)} ${String(l.at).padStart(6)} → ${(l.at + timing[l.id]).toFixed(2)}  (${timing[l.id]}s)`);
}
