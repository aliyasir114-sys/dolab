// Original background music, synthesised here (no samples, no licence questions): out/music.wav, 90 s, 48 kHz stereo.
// 120 BPM, so a beat is half a second and every scene cut lands on one (timeline.js). Deterministic: same file every run.
//
// Sections follow the story: a ticking clock under the hook, a dark heartbeat under the problem, a riser and a bell
// for the logo, a half-time groove while the item is added, the full groove (four on the floor, sidechain pump,
// ping-pong arpeggio) through the app, a break for "soon", and the groove back with a bell for the call to action.
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { OUT_DIR, isMain } from "./lib.mjs";
import { DURATION } from "../composition/timeline.js";

export const RATE = 48000;
const BEAT = 0.5, STEP = BEAT / 4, N = DURATION * RATE, TAU = 2 * Math.PI;
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);

// Am9 · Fmaj7 · Cadd9 · G6, two bars (4 s) each; bass roots underneath.
const CHORDS = [[57, 60, 64, 67, 71], [53, 57, 60, 64, 69], [48, 55, 60, 62, 64], [55, 59, 62, 64, 67]];
const ROOTS = [33, 29, 36, 31];
const chordIx = (t) => Math.floor(t / 4) % 4;

export function section(t) {
  if (t < 4) return "hook";
  if (t < 12) return "problem";
  if (t < 18) return "logo";
  if (t < 35) return "half";
  if (t < 75) return "full";
  if (t < 83) return "break";
  if (t < 88.5) return "cta";
  return "end";
}
const grooving = (s) => s === "full" || s === "cta";

export function synth() {
  let seed = 12345; // reset on every call: the same music every run
  const noise = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 2 ** 31) - 1;
  const bus = () => ({ L: new Float32Array(N), R: new Float32Array(N) });
  const pad = bus(), dry = bus(), arp = bus(), send = bus();
  const put = (b, i, l, r = l) => { if (i >= 0 && i < N) { b.L[i] += l; b.R[i] += r; } };
  const hit = (t0, len, fn) => { const s = Math.round(t0 * RATE); for (let k = 0, n = Math.round(len * RATE); k < n; k++) fn(s + k, k / RATE); };

  // Sidechain pump: everything melodic ducks a little after each kick.
  const kickTimes = [];
  for (let s = 0; s < DURATION / STEP; s++) {
    const t = s * STEP, sec = section(t);
    if ((grooving(sec) && s % 4 === 0) || (sec === "half" && s % 8 === 0)) kickTimes.push(t);
  }
  const pump = new Float32Array(N).fill(1);
  for (const [j, t] of kickTimes.entries()) {
    const i0 = Math.round(t * RATE), i1 = Math.round((kickTimes[j + 1] ?? t + 1) * RATE);
    for (let i = i0; i < Math.min(i1, N); i++) pump[i] = 1 - 0.55 * Math.exp(-(i - i0) / RATE / 0.09);
  }

  // Pad: three detuned saws per chord note, through a two-pole low-pass that opens with the story.
  const cutoff = (t) => { const s = section(t); return s === "hook" ? 0.025 : s === "problem" ? 0.03 : s === "break" ? 0.06 : s === "end" ? 0.05 : 0.085; };
  for (let c = 0; c * 4 < DURATION; c++) {
    const t0 = c * 4, notes = CHORDS[c % 4];
    for (const n of notes) for (const [det, pan] of [[-0.11, 0], [0, 0.5], [0.11, 1]]) {
      const f = hz(n + det); let ph = (n * 0.37 + det) % 1;
      const len = (c * 4 + 4 >= DURATION ? DURATION - t0 : 4.7);
      hit(t0, len, (i, x) => {
        ph += f / RATE; ph -= Math.floor(ph);
        const env = Math.min(1, x / 0.3) * (x > 4 ? Math.max(0, 1 - (x - 4) / 0.7) : 1);
        const v = (2 * ph - 1) * env * 0.05;
        put(pad, i, v * (1 - pan), v * pan);
      });
    }
  }
  for (const ch of ["L", "R"]) {
    let a = 0, b = 0; const x = pad[ch];
    for (let i = 0; i < N; i++) { const k = cutoff(i / RATE); a += k * (x[i] - a); b += k * (a - b); x[i] = b * pump[i]; }
  }

  // Drums, bass and arpeggio on a sixteenth-note grid.
  for (let s = 0; s < DURATION / STEP; s++) {
    const t = s * STEP, sec = section(t), beat = s % 4 === 0;
    const kick = (amp) => hit(t, 0.4, (i, x) => {
      const f = 48 + 110 * Math.exp(-x * 35);
      const click = x < 0.004 ? noise() * 0.3 * (1 - x / 0.004) : 0;
      put(dry, i, amp * (Math.sin(TAU * f * x) * Math.exp(-x * 7) + click));
    });
    if ((grooving(sec) && beat) || (sec === "half" && s % 8 === 0)) kick(0.85);
    if (sec === "problem" && s % 8 === 0) { kick(0.45); hit(t + 0.2, 0.3, (i, x) => put(dry, i, 0.3 * Math.sin(TAU * 52 * x) * Math.exp(-x * 9))); }

    // Clap: beats 2 and 4 in the groove, beat 3 in half time; a snare roll into the "soon" break.
    const clap = (amp) => { let lp = 0; hit(t, 0.25, (i, x) => {
      const n = noise(); lp += 0.25 * (n - lp); const hp = n - lp;
      const env = Math.exp(-x * 18) * (x < 0.012 ? 0.7 + 0.3 * Math.sin(x * 900) : 1);
      const body = 0.4 * Math.sin(TAU * 190 * x) * Math.exp(-x * 30);
      const v = amp * (hp * env + body);
      put(dry, i, v * 0.95, v); put(send, i, v * 0.5);
    }); };
    if ((grooving(sec) && s % 8 === 4) || (sec === "half" && s % 16 === 8)) clap(0.4);
    if (t >= 73 && t < 75) clap(0.08 + 0.22 * ((t - 73) / 2));

    // Hats: sixteenths with accents in the groove, eighths in half time, a soft tick under the hook.
    const hat = (amp, decay, pan) => { let lp = 0; hit(t, 0.2, (i, x) => { const n = noise(); lp += 0.5 * (n - lp); const v = amp * (n - lp) * Math.exp(-x * decay); put(dry, i, v * (1 - pan), v * pan); }); };
    if (grooving(sec)) { hat([0.16, 0.06, 0.1, 0.06][s % 4], 90, s % 2 ? 0.7 : 0.4); if (s % 4 === 2) hat(0.09, 14, 0.6); }
    if (sec === "half" && s % 2 === 0) hat(s % 4 ? 0.1 : 0.06, 80, 0.55);
    if (sec === "hook" && s % 2 === 0) hat(0.07, 140, 0.5);

    // Bass: eighths on the root, an octave jump at the end of each beat group.
    if ((grooving(sec) || sec === "half") && s % 2 === 0) {
      const n = ROOTS[chordIx(t)] + (s % 8 === 6 ? 12 : 0), f = hz(n + 12); let lp = 0, ph = 0;
      hit(t, 0.24, (i, x) => {
        ph += f / RATE; ph -= Math.floor(ph);
        lp += 0.05 * ((2 * ph - 1) - lp);
        const v = 0.42 * (0.6 * lp + 0.5 * Math.sin(TAU * f * x)) * Math.min(1, x / 0.005) * Math.exp(-x * 5) * pump[Math.min(i, N - 1)];
        put(dry, i, v);
      });
    }

    // Arpeggio: chord tones rising and falling; sixteenths in the groove, eighths elsewhere.
    const arpOn = (sec === "logo" && t >= 14) || sec === "half" || grooving(sec) || sec === "break";
    if (arpOn && (grooving(sec) || s % 2 === 0)) {
      const notes = CHORDS[chordIx(t)], pat = [0, 2, 4, 3, 1, 3, 2, 4];
      const n = notes[pat[s % 8]] + 12, f = hz(n), amp = sec === "break" ? 0.07 : grooving(sec) ? 0.075 : 0.06;
      hit(t, 0.35, (i, x) => {
        const v = amp * (Math.sin(TAU * f * x) + 0.18 * Math.sin(TAU * 3 * f * x) + 0.06 * Math.sin(TAU * 5 * f * x)) * Math.min(1, x / 0.003) * Math.exp(-x * 11);
        put(arp, i, v * 0.8, v * 0.6);
      });
    }
  }

  // Ping-pong echo on the arpeggio (a dotted eighth), then into the mix with a little pump.
  {
    const d = Math.round(0.375 * RATE), fb = 0.38;
    const eL = new Float32Array(N), eR = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      const inL = arp.L[i], inR = arp.R[i];
      eL[i] = (i >= d ? eR[i - d] * fb : 0) + inR * 0.5;
      eR[i] = (i >= d ? eL[i - d] * fb : 0) + inL * 0.5;
      const p = 0.75 + 0.25 * pump[i];
      put(dry, i, (inL + eL[i] * 0.55) * p, (inR + eR[i] * 0.55) * p);
      put(send, i, (inL + inR) * 0.25);
    }
  }

  // Risers into the logo and the call to action: filtered noise and a rising tone, cut just before the drop.
  for (const end of [12, 83]) {
    let lp = 0;
    hit(end - 2.5, 2.47, (i, x) => {
      const k = x / 2.5, n = noise(); lp += (0.01 + 0.4 * k * k) * (n - lp);
      const tone = Math.sin(TAU * (200 + 900 * k * k) * x) * 0.25;
      const v = 0.22 * k * k * (lp + tone);
      put(dry, i, v * (0.5 + 0.5 * Math.sin(x * 9)), v * (0.5 - 0.5 * Math.sin(x * 9)));
      put(send, i, v * 0.6);
    });
  }
  // Impacts: a sub boom and a crash on the drops and the last chord.
  for (const t0 of [12, 83, 88.5]) {
    let lp = 0;
    hit(t0, 2.2, (i, x) => {
      const boom = 0.75 * Math.sin(TAU * (42 + 70 * Math.exp(-x * 18)) * x) * Math.exp(-x * 2.2);
      const n = noise(); lp += 0.3 * (n - lp);
      const crash = 0.12 * (n - lp) * Math.exp(-x * 2.5);
      put(dry, i, boom + crash, boom - crash * 0.6); put(send, i, crash * 1.5);
    });
  }
  // A bell motif (A, C, E rising) on the logo and the call to action: the sound of DOLAB.
  for (const t0 of [12, 83]) for (const [k, n] of [76, 81, 84, 88].entries()) {
    const f = hz(n);
    hit(t0 + k * STEP, 2.5, (i, x) => {
      const v = 0.11 * (Math.sin(TAU * f * x) + 0.45 * Math.sin(TAU * 2.76 * f * x) * Math.exp(-x * 4) + 0.2 * Math.sin(TAU * 5.4 * f * x) * Math.exp(-x * 8)) * Math.exp(-x * 2.2);
      const pan = 0.3 + 0.13 * k;
      put(dry, i, v * (1 - pan), v * pan); put(send, i, v * 1.2);
    });
  }

  // Reverb on the send (Schroeder: four damped combs, two all-passes, offset for width), pads sent too.
  for (let i = 0; i < N; i++) { send.L[i] += pad.L[i] * 0.6; send.R[i] += pad.R[i] * 0.6; }
  const reverb = (x, off) => {
    const y = new Float32Array(N);
    for (const len of [1687, 1601, 2053, 2251].map((l) => l + off)) {
      const buf = new Float32Array(len); let j = 0, lp = 0;
      for (let i = 0; i < N; i++) { const o = buf[j]; lp += 0.3 * (o - lp); buf[j] = x[i] + lp * 0.82; j = (j + 1) % len; y[i] += o * 0.25; }
    }
    for (const len of [601, 241].map((l) => l + off)) {
      const buf = new Float32Array(len); let j = 0;
      for (let i = 0; i < N; i++) { const o = buf[j], v = y[i] + o * 0.5; buf[j] = v; y[i] = o - v * 0.5; j = (j + 1) % len; }
    }
    return y;
  };
  const wetL = reverb(send.L, 0), wetR = reverb(send.R, 61);

  // Master: sum, gentle saturation, fade in and out, normalise to -1 dBFS.
  const L = new Float32Array(N), R = new Float32Array(N);
  let peak = 0;
  for (let i = 0; i < N; i++) {
    const t = i / RATE, g = Math.min(1, t / 0.4) * (t > DURATION - 1.2 ? (DURATION - t) / 1.2 : 1);
    L[i] = Math.tanh(1.3 * (pad.L[i] + dry.L[i] + 0.45 * wetL[i])) * g;
    R[i] = Math.tanh(1.3 * (pad.R[i] + dry.R[i] + 0.45 * wetR[i])) * g;
    peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
  }
  const k = 10 ** (-1 / 20) / peak;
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
