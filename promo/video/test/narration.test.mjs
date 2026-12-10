import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { CHORUS, NARRATION, VOICES, mouthOf, partsOf, sayFor, subChunks, activeSub } from "../composition/narration.js";
import { SCENES, DURATION } from "../composition/timeline.js";
import { ROOT } from "../scripts/lib.mjs";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");

test("three characters with their own voices; Rana and Khaled together", () => {
  assert.deepEqual(Object.keys(VOICES).sort(), ["khaled", "lamees", "rana"]);
  for (const v of Object.values(VOICES)) assert.match(v.id, /^[A-Za-z0-9]{20}$/);
  assert.equal(new Set(Object.values(VOICES).map((v) => v.id)).size, 3);
  assert.deepEqual(partsOf("both"), ["rana", "khaled"]);
  assert.deepEqual(partsOf("lamees"), ["lamees"]);
  for (const ps of Object.values(CHORUS)) for (const p of ps) assert.ok(VOICES[p], p);
});

test("sayFor: the voice's tag unless the line sets its own", () => {
  const v = { tag: "[calm]" };
  assert.equal(sayFor({ text: "أ" }, v), "[calm] أ");
  assert.equal(sayFor({ text: "أ", tag: "" }, v), "أ");
  assert.equal(sayFor({ text: "أ", say: "ب", tag: "[x]" }, {}), "[x] ب");
});

test("mouthOf: follows the envelope of the speaker's own voice, shut otherwise", () => {
  const lines = [{ id: "a", at: 1, speaker: "rana" }, { id: "b", at: 3, speaker: "both" }];
  const timing = { a: 1, b: 1 }, env = { a: [0, 1, 0.5], "b-rana": [0.2], "b-khaled": [0.8] };
  assert.ok(Math.abs(mouthOf(lines, timing, env, "rana", 1 + 1 / 30) - 1) < 1e-6);
  assert.equal(mouthOf(lines, timing, env, "khaled", 1.5), 0);
  assert.equal(mouthOf(lines, timing, env, "khaled", 3.2), 0.8);
  assert.equal(mouthOf(lines, timing, env, "rana", 3.2), 0.2);
  assert.equal(mouthOf(lines, timing, env, "rana", 5), 0);
});

test("subChunks: short pieces that fill the line's time in order", () => {
  const line = { text: "كل قطعة في مكانها: متاحة، في الغسيل، أو مخزّنة. بضغطة واحدة تعرف ماذا تلبس اليوم.", at: 10 };
  const c = subChunks(line, 6);
  assert.ok(c.length >= 2, JSON.stringify(c));
  assert.equal(c.map((x) => x.text).join(" "), line.text);
  assert.equal(c[0].from, 10);
  assert.ok(Math.abs(c.at(-1).to - 16) < 1e-9);
  for (let i = 1; i < c.length; i++) assert.equal(c[i].from, c[i - 1].to);
  for (const x of c) assert.ok(x.text.length <= 32, x.text);
});

test("activeSub: shown while spoken, hidden for lines already on screen", () => {
  const lines = [{ id: "a", at: 1, text: "أ ب", sub: false }, { id: "b", at: 3, text: "ج د" }];
  const timing = { a: 1.5, b: 1 };
  assert.equal(activeSub(lines, timing, 1.2), null);
  assert.equal(activeSub(lines, timing, 3.5).text, "ج د");
  assert.equal(activeSub(lines, timing, 3.5).speaker, undefined);
  assert.equal(activeSub(lines, timing, 5), null);
  assert.equal(activeSub(lines, {}, 3.5), null, "no timing, no subtitles");
});

for (const lang of LANGS) {
  test(`narration ${lang}: every character speaks, each line inside its scene`, () => {
    const lines = NARRATION[lang];
    assert.ok(lines.length >= 10);
    assert.equal(new Set(lines.map((l) => l.id)).size, lines.length);
    for (const l of lines) {
      assert.ok(VOICES[l.speaker] || CHORUS[l.speaker], l.id);
      const s = SCENES.find((x) => x.id === l.scene);
      assert.ok(s && l.at >= s.start && l.at < s.end, `${l.id} at ${l.at}`);
    }
    assert.deepEqual([...new Set(lines.map((l) => l.speaker))].sort(), ["both", "khaled", "lamees", "rana"]);
    for (let i = 1; i < lines.length; i++) assert.ok(lines[i].at > lines[i - 1].at, lines[i].id);
  });

  test(`narration ${lang}: the recorded lines fit, with no overlap`, async () => {
    const timing = JSON.parse(await readFile(path.join(ROOT, "assets", "voice", lang, "timing.json"), "utf8"));
    const lines = NARRATION[lang];
    for (const [i, l] of lines.entries()) {
      const d = timing[l.id];
      assert.ok(d > 0.3, `${l.id} not recorded`);
      const env = JSON.parse(await readFile(path.join(ROOT, "assets", "voice", lang, "envelope.json"), "utf8"));
      assert.ok(Math.abs(env[l.id].length / 30 - d) < 0.1, `${l.id}: envelope ${env[l.id].length} frames for ${d}s`);
      const end = l.at + d;
      const next = lines[i + 1];
      if (next) assert.ok(end + 0.15 <= next.at, `${l.id} ends ${end.toFixed(2)}, ${next.id} starts ${next.at}`);
      const s = SCENES.find((x) => x.id === l.scene);
      assert.ok(end <= s.end + 0.8, `${l.id} runs ${(end - s.end).toFixed(2)}s past its scene`);
    }
    const last = lines.at(-1);
    assert.ok(last.at + timing[last.id] <= DURATION - 0.6, "the voice ends before the video");
  });
}
