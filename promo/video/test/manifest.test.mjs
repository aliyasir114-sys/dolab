import { test } from "node:test";
import assert from "node:assert/strict";
import { readManifest } from "../scripts/lib.mjs";
import { GARMENTS } from "../assets/garments.mjs";

const FIELDS = ["file", "garment", "name_ar", "name_en", "category_ar", "category_en", "color_ar", "color_en", "status"];

test("manifest has 12 complete entries", async () => {
  const m = await readManifest();
  assert.equal(m.length, 12);
  for (const e of m) {
    for (const f of FIELDS) assert.ok(typeof e[f] === "string" && e[f].length > 0, `${e.file}: ${f}`);
    assert.ok(Number.isInteger(e.wears) && e.wears >= 0 && e.wears <= 30, `${e.file}: wears`);
    assert.match(e.file, /\.jpg$/);
    assert.doesNotMatch(JSON.stringify(e), /Zol|زول/);
  }
  assert.equal(new Set(m.map((e) => e.file)).size, 12);
  assert.equal(new Set(m.map((e) => e.garment)).size, 12);
});

test("statuses and wears give the screens something to show", async () => {
  const m = await readManifest();
  const n = (s) => m.filter((e) => e.status === s).length;
  assert.ok(n("available") >= 6);
  assert.ok(n("laundry") >= 2);
  assert.ok(n("for_sale") >= 2);
  for (const e of m) assert.ok(["available", "laundry", "for_sale", "stored"].includes(e.status));
  assert.ok(m.filter((e) => e.wears === 0).length >= 2);
});

test("every garment draws a 1080x1350 SVG", async () => {
  const m = await readManifest();
  for (const e of m) {
    assert.equal(typeof GARMENTS[e.garment], "function", e.garment);
    const svg = GARMENTS[e.garment]();
    assert.ok(svg.startsWith("<svg"), e.garment);
    assert.ok(svg.includes('viewBox="0 0 1080 1350"'), e.garment);
  }
});
