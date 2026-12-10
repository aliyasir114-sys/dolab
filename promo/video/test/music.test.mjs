import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { RATE, synth } from "../scripts/music.mjs";
import { DURATION } from "../composition/timeline.js";

const a = synth();
const rms = (from, to) => {
  let s = 0;
  const i0 = Math.round(from * RATE), i1 = Math.round(to * RATE);
  for (let i = i0; i < i1; i++) s += (a.L[i] ** 2 + a.R[i] ** 2) / 2;
  return Math.sqrt(s / (i1 - i0));
};
const db = (x) => 20 * Math.log10(x);

test("90 s of stereo, under -1 dBFS", () => {
  assert.equal(a.L.length, DURATION * RATE);
  assert.equal(a.R.length, DURATION * RATE);
  let peak = 0;
  for (let i = 0; i < a.L.length; i++) peak = Math.max(peak, Math.abs(a.L[i]), Math.abs(a.R[i]));
  assert.ok(db(peak) <= -0.9, `peak ${db(peak).toFixed(2)} dBFS`);
});

test("same music every run", () => {
  const b = synth();
  const h = (x) => createHash("sha256").update(Buffer.from(x.L.buffer)).update(Buffer.from(x.R.buffer)).digest("hex");
  assert.equal(h(a), h(b));
});

test("it builds: quiet hook, full groove, a break for 'soon', back for the call to action", () => {
  const hook = rms(0.5, 3.5), full = rms(40, 70), brk = rms(76, 80.5), cta = rms(83.5, 88);
  assert.ok(db(full) - db(hook) >= 6, `hook ${db(hook).toFixed(1)} vs full ${db(full).toFixed(1)}`);
  assert.ok(db(full) - db(brk) >= 3, `break ${db(brk).toFixed(1)} vs full ${db(full).toFixed(1)}`);
  assert.ok(db(cta) - db(brk) >= 3, `cta ${db(cta).toFixed(1)} vs break ${db(brk).toFixed(1)}`);
});

test("stereo, not mono", () => {
  let d = 0, s = 0;
  for (let i = 40 * RATE; i < 50 * RATE; i++) { d += (a.L[i] - a.R[i]) ** 2; s += (a.L[i] + a.R[i]) ** 2; }
  assert.ok(d / s > 0.02, `side/mid ${(d / s).toFixed(3)}`);
});

test("the beat lands on the scene cuts (kick at 36 s, half a beat later quieter)", () => {
  const onBeat = rms(36, 36.06), offBeat = rms(36.25, 36.31);
  assert.ok(onBeat > offBeat * 1.5, `${onBeat} vs ${offBeat}`);
});
