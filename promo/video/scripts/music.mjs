// Original background music, synthesised here (no samples, no licence questions): out/music.wav, 90 s, 48 kHz stereo.
// 120 BPM, so a beat is half a second and every scene cut lands on one (timeline.js). Deterministic: same file every run.
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { OUT_DIR, isMain } from "./lib.mjs";
import { DURATION } from "../composition/timeline.js";

export const RATE = 48000;
const BEAT = 0.5, N = DURATION * RATE;
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);
// A minor: Am F C G, two bars (4 s) each.
const CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]];
const chordAt = (t) => CHORDS[Math.floor(t / 4) % 4];

// Sections (seconds): what plays when.
const groove = (t) => (t >= 18 && t < 75) || (t >= 83 && t < 88.5);
const pulse = (t) => t >= 4 && t < 12;

let seed = 12345;
const noise = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 2 ** 31) - 1;

export function synth() {
  const L = new Float32Array(N), R = new Float32Array(N);
  const add = (i, l, r = l) => { if (i >= 0 && i < N) { L[i] += l; R[i] += r; } };
  const hit = (t0, len, fn) => { const s = Math.round(t0 * RATE); for (let k = 0; k < len * RATE; k++) fn(s + k, k / RATE); };

  // Pad: detuned additive saws through a one-pole low-pass, chord by chord, crossfaded.
  let lpL = 0, lpR = 0;
  for (let i = 0; i < N; i++) {
    const t = i / RATE, seg = t % 4, notes = chordAt(t);
    const env = Math.min(1, seg / 0.6) * Math.min(1, (4 - seg) / 0.4 + 0.15);
    let l = 0, r = 0;
    for (const n of notes) for (const [det, side] of [[-0.12, 0], [0.12, 1]]) {
      const f = hz(n + det);
      for (let h = 1; h <= 5; h++) { const v = Math.sin(2 * Math.PI * f * h * t) / h; if (side) r += v; else l += v; }
    }
    const bright = t < 12 ? 0.04 : t >= 75 && t < 83 ? 0.08 : 0.12; // darker in the problem, opens with the logo
    lpL += bright * (l - lpL); lpR += bright * (r - lpR);
    const fadeIn = Math.min(1, t / 1.5);
    add(i, 0.05 * env * fadeIn * lpL, 0.05 * env * fadeIn * lpR);
  }

  for (let b = 0; b < DURATION / BEAT; b++) {
    const t = b * BEAT;
    if (groove(t)) {
      // Kick on every beat, clap on 2 and 4, hats on the eighths, bass on the root.
      hit(t, 0.35, (i, x) => { const f = 45 + 80 * Math.exp(-x * 30); add(i, 0.5 * Math.sin(2 * Math.PI * f * x) * Math.exp(-x * 9)); });
      if (b % 2 === 1) hit(t, 0.18, (i, x) => { const v = 0.16 * noise() * Math.exp(-x * 22); add(i, v * 0.9, v); });
      for (const off of [0, BEAT / 2]) {
        let prev = 0;
        hit(t + off, 0.05, (i, x) => { const n = noise(); const v = 0.06 * (n - prev) * Math.exp(-x * 80); prev = n; add(i, v * (off ? 0.6 : 1), v * (off ? 1 : 0.6)); });
      }
      const root = hz(chordAt(t)[0] - 24);
      for (const off of [0, BEAT / 2]) hit(t + off, 0.22, (i, x) => add(i, 0.2 * (Math.sin(2 * Math.PI * root * x) + 0.3 * Math.sin(4 * Math.PI * root * x)) * Math.exp(-x * 7)));
    } else if (pulse(t)) {
      const root = hz(chordAt(t)[0] - 24);
      hit(t, 0.4, (i, x) => add(i, 0.22 * Math.sin(2 * Math.PI * root * x) * Math.exp(-x * 5)));
    } else if (t < 4) {
      let prev = 0; // the hook: a clock ticking
      hit(t, 0.03, (i, x) => { const n = noise(); add(i, 0.05 * (n - prev) * Math.exp(-x * 120)); prev = n; });
    }
    // Pluck arpeggio over the groove and the "soon" break.
    if ((t >= 18 && t < 88.5)) {
      const notes = chordAt(t);
      for (let k = 0; k < 2; k++) {
        const n = notes[(b * 2 + k) % 3] + 12, f = hz(n), pan = k ? [0.5, 1] : [1, 0.5];
        hit(t + k * BEAT / 2, 0.3, (i, x) => { const v = 0.05 * (Math.sin(2 * Math.PI * f * x) + 0.25 * Math.sin(6 * Math.PI * f * x)) * Math.exp(-x * 12); add(i, v * pan[0], v * pan[1]); });
      }
    }
  }

  // Risers into the logo (12 s) and the call to action (83 s), then an impact on each, and on the last chord.
  for (const end of [12, 83]) {
    let prev = 0;
    hit(end - 2, 2, (i, x) => { const n = noise(); const v = 0.1 * (x / 2) ** 2 * (n - prev); prev = n; add(i, v, -v); });
  }
  for (const t0 of [12, 83, 88.5]) hit(t0, 1.5, (i, x) => add(i, 0.55 * Math.sin(2 * Math.PI * (40 + 60 * Math.exp(-x * 20)) * x) * Math.exp(-x * 2.5)));

  // Fade out the last second, soft-clip, normalise to -3 dBFS.
  let peak = 0;
  for (let i = 0; i < N; i++) {
    const t = i / RATE, g = t > DURATION - 1 ? (DURATION - t) : 1;
    L[i] = Math.tanh(L[i] * 1.2) * g; R[i] = Math.tanh(R[i] * 1.2) * g;
    peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
  }
  const k = 10 ** (-3 / 20) / peak;
  for (let i = 0; i < N; i++) { L[i] *= k; R[i] *= k; }
  return { L, R };
}

export function wav({ L, R }) {
  const n = L.length, buf = Buffer.alloc(44 + n * 4);
  buf.write("RIFF", 0); buf.writeUInt32LE(36 + n * 4, 4); buf.write("WAVEfmt ", 8);
  buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(RATE, 24);
  buf.writeUInt32LE(RATE * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write("data", 36); buf.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n; i++) {
    buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i])) * 32767), 44 + i * 4);
    buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i])) * 32767), 46 + i * 4);
  }
  return buf;
}

export async function music() {
  await mkdir(OUT_DIR, { recursive: true });
  const out = path.join(OUT_DIR, "music.wav");
  await writeFile(out, wav(synth()));
  return out;
}

if (isMain(import.meta.url)) console.log(await music());
