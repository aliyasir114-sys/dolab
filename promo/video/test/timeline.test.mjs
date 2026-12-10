import { test } from "node:test";
import assert from "node:assert/strict";
import { DURATION, FPS, SCENES, sceneAt, step } from "../composition/timeline.js";
import { COPY, SITE_URL, dir } from "../composition/copy.js";

test("nine contiguous story scenes from 0 to 90 s, cut on half-second beats", () => {
  assert.equal(DURATION, 90);
  assert.equal(FPS, 30);
  assert.deepEqual(SCENES.map((s) => s.id), ["chaos", "call", "app", "date", "life", "world", "delivery", "thanks", "cta"]);
  assert.equal(SCENES[0].start, 0);
  assert.equal(SCENES.at(-1).end, DURATION);
  for (let i = 1; i < SCENES.length; i++) assert.equal(SCENES[i].start, SCENES[i - 1].end);
  for (const s of SCENES) assert.equal((s.start * 2) % 1, 0, s.id);
});

test("sceneAt finds the scene and its progress", () => {
  assert.equal(sceneAt(0).scene.id, "chaos");
  assert.equal(sceneAt(0).p, 0);
  assert.equal(sceneAt(5.5).p, 0.5);
  assert.equal(sceneAt(85).scene.id, "cta");
  assert.equal(sceneAt(89.999).scene.id, "cta");
  assert.ok(sceneAt(89.999).p < 1);
  assert.equal(step(0.5, 0.25, 0.75), 0.5);
  assert.equal(step(0.1, 0.25, 0.75), 0);
  assert.equal(step(0.9, 0.25, 0.75), 1);
});

test("copy: both languages, the spec's words, the right name", () => {
  assert.deepEqual(Object.keys(COPY.ar).sort(), Object.keys(COPY.en).sort());
  assert.deepEqual(COPY.ar.names, { rana: "رنا", khaled: "خالد", lamees: "لميس", both: "رنا وخالد" });
  assert.equal(COPY.ar.soonBadge, "قريباً");
  assert.equal(COPY.ar.tryOnNote, "النتيجة تقريبية، ولا تضمن المقاس الحقيقي أو طريقة سقوط القماش.");
  assert.equal(SITE_URL, "dolab.app");
  assert.ok(COPY.ar.cta.includes(SITE_URL) && COPY.en.cta.includes(SITE_URL));
  assert.equal(COPY.ar.brand, "دولاب");
  assert.equal(COPY.en.brand, "DOLAB");
  assert.doesNotMatch(JSON.stringify(COPY), /Zol|زول|للبيع|for sale/i);
  assert.equal(dir("ar"), "rtl");
  assert.equal(dir("en"), "ltr");
});
