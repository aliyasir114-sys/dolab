import { test } from "node:test";
import assert from "node:assert/strict";
import { DURATION, FPS, SCENES, sceneAt, step } from "../composition/timeline.js";
import { COPY, SITE_URL, dir } from "../composition/copy.js";

test("nine contiguous scenes from 0 to 90 s", () => {
  assert.equal(DURATION, 90);
  assert.equal(FPS, 30);
  assert.deepEqual(SCENES.map((s) => [s.id, s.start, s.end]), [
    ["hook", 0, 4], ["problem", 4, 12], ["logo", 12, 18], ["snap", 18, 35], ["sorted", 35, 50],
    ["story", 50, 62], ["insight", 62, 75], ["soon", 75, 83], ["cta", 83, 90],
  ]);
});

test("sceneAt finds the scene and its progress", () => {
  assert.equal(sceneAt(0).scene.id, "hook");
  assert.equal(sceneAt(0).p, 0);
  assert.equal(sceneAt(2).p, 0.5);
  assert.equal(sceneAt(83).scene.id, "cta");
  assert.equal(sceneAt(89.999).scene.id, "cta");
  assert.ok(sceneAt(89.999).p < 1);
  assert.equal(step(0.5, 0.25, 0.75), 0.5);
  assert.equal(step(0.1, 0.25, 0.75), 0);
  assert.equal(step(0.9, 0.25, 0.75), 1);
});

test("copy: both languages, the spec's words, the right name", () => {
  assert.deepEqual(Object.keys(COPY.ar).sort(), Object.keys(COPY.en).sort());
  assert.equal(COPY.ar.hook, "دولابك مليان… وما عندك شي تلبسه؟");
  assert.equal(COPY.ar.sorted, "كل قطعة في مكانها: متاح، في الغسيل، مخزّن.");
  assert.equal(COPY.en.hook, "A full closet… and nothing to wear?");
  assert.equal(SITE_URL, "dolab.app");
  assert.ok(COPY.ar.cta.includes(SITE_URL) && COPY.en.cta.includes(SITE_URL));
  assert.equal(COPY.ar.brand, "دولاب");
  assert.equal(COPY.en.brand, "DOLAB");
  assert.doesNotMatch(JSON.stringify(COPY), /Zol|زول|للبيع|for sale/i);
  assert.equal(dir("ar"), "rtl");
  assert.equal(dir("en"), "ltr");
});
