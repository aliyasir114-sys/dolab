import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { ROOT, readManifest } from "../scripts/lib.mjs";

const FIELDS = ["file", "source", "name_ar", "name_en", "category_ar", "category_en", "color_ar", "color_en", "status"];
const SUPPLIED = path.join(ROOT, "assets", "supplied");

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
});

test("statuses and wears give the screens something to show", async () => {
  const m = await readManifest();
  const n = (s) => m.filter((e) => e.status === s).length;
  assert.ok(n("available") >= 6);
  assert.ok(n("laundry") >= 2);
  assert.ok(n("stored") >= 2);
  for (const e of m) assert.ok(["available", "laundry", "repair", "stored"].includes(e.status));
  assert.ok(m.filter((e) => e.wears === 0).length >= 2);
});

test("one piece for the snap scene (a dress, her voice), one for the story scene (a shirt, his)", async () => {
  const m = await readManifest();
  const snap = m.filter((e) => e.role === "snap"), story = m.filter((e) => e.role === "story");
  assert.equal(snap.length, 1);
  assert.equal(story.length, 1);
  assert.equal(snap[0].category_en, "Dress");
  assert.equal(story[0].category_en, "Shirt");
  assert.equal(story[0].status, "available"); // only available items can be worn
});

test("every crop lies inside its supplied image (Ali's images, no people)", { skip: !existsSync(SUPPLIED) && "assets/supplied/ not present" }, async () => {
  for (const e of await readManifest()) {
    const [w, h] = execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path.join(SUPPLIED, e.source)]).toString().trim().split(",").map(Number);
    const [x, y, cw, ch] = e.crop;
    assert.ok(x >= 0 && y >= 0 && x + cw <= w && y + ch <= h, `${e.file}: ${e.crop} outside ${w}x${h}`);
    assert.ok(Math.abs(cw / ch - 0.8) < 0.02, `${e.file}: crop is not 4:5`);
  }
});
