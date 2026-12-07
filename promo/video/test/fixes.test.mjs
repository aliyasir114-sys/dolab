// Tests for the final review's findings (Important 1-4).
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import path from "node:path";
import { ROOT, SHOTS_DIR, frameAt, isMain, openStage } from "../scripts/lib.mjs";
import { SCENES } from "../composition/timeline.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const at = (id, p) => { const s = SCENES.find((x) => x.id === id); return s.start + p * (s.end - s.start); };
const APP = ["snap", "sorted", "story", "insight"];
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

test("isMain matches paths with spaces and Arabic letters", () => {
  const p = "/home/u/مشاريع/My Projects/dolab/promo/video/scripts/seed.mjs";
  assert.equal(isMain(new URL(`file://${encodeURI(p)}`).href, p), true);
  assert.equal(isMain("file:///other.mjs", p), false);
});

test("playwright comes from promo/video's own package, loaded in one place", async () => {
  const pkg = JSON.parse(await readFile(path.join(ROOT, "package.json"), "utf8"));
  assert.ok(pkg.devDependencies?.playwright, "playwright devDependency");
  for (const f of await readdir(path.join(ROOT, "scripts"))) {
    if (f === "lib.mjs") continue;
    assert.doesNotMatch(await readFile(path.join(ROOT, "scripts", f), "utf8"), /require\(\s*\)?\s*\(?"playwright"/, f);
  }
});

// Captions must fit above the phone in both languages (en wrapped to 3 lines and ran under it).
for (const lang of ["ar", "en"]) {
  test(`captions clear the phone (${lang})`, async () => {
    const s = await openStage(lang);
    opened.push(s);
    for (const id of APP) {
      await s.page.evaluate((v) => window.seek(v), at(id, 0.5));
      const { cap, ph } = await s.page.evaluate(() => ({
        cap: document.querySelector("#stage .caption-app").getBoundingClientRect().bottom,
        ph: document.querySelector("#stage .phone").getBoundingClientRect().top,
      }));
      assert.ok(cap <= ph - 10, `${id}: caption ends ${Math.round(cap)}, phone starts ${Math.round(ph)}`);
    }
  });
}

// Nothing of the phone (and so no app text) is drawn in the bottom 420 px platform zone.
for (const lang of LANGS) {
  test(`bottom platform zone stays empty in app scenes (${lang})`, async () => {
    const s = await openStage(lang);
    opened.push(s);
    for (const id of APP) for (const p of [0.3, 0.6, 0.9]) {
      await s.page.evaluate((v) => window.seek(v), at(id, p));
      const png = await s.page.screenshot({ clip: { x: 0, y: 1500, width: 1080, height: 420 } });
      const { greyOnly } = await import("../scripts/lib.mjs");
      const { execFileSync } = await import("node:child_process");
      const raw = execFileSync("ffmpeg", ["-loglevel", "error", "-i", "pipe:0", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"], { input: png });
      const dark = raw.filter((v) => v < 0xE0).length;
      assert.ok(dark === 0, `${id}@${p}: ${dark} dark pixels below y=1500`);
    }
    // The story's wear count is visible above the zone.
    const taps = JSON.parse(await readFile(path.join(SHOTS_DIR, lang, "taps.json"), "utf8"));
    await s.page.evaluate((v) => window.seek(v), at("story", 0.8));
    const y = await s.page.evaluate((t) => {
      const ph = document.querySelector("#stage .phone"), sc = ph.firstElementChild.getBoundingClientRect();
      return sc.top + (t.wearCount.y - Number(ph.dataset.scroll)) * (sc.width / 390);
    }, taps);
    assert.ok(y > 500 && y < 1400, `wear count at y=${Math.round(y)}`);
  });
}

for (const lang of LANGS) {
  test(`story's +1 reads left-to-right and leaves the count visible (${lang})`, async () => {
    const s = await openStage(lang);
    opened.push(s);
    const taps = JSON.parse(await readFile(path.join(SHOTS_DIR, lang, "taps.json"), "utf8"));
    await s.page.evaluate((v) => window.seek(v), at("story", 0.75));
    const r = await s.page.evaluate((t) => {
      const b = document.querySelector("#stage .plus-one");
      const ph = document.querySelector("#stage .phone"), sc = ph.firstElementChild.getBoundingClientRect();
      const k = sc.width / 390, cx = sc.left + t.wearCount.x * k, cy = sc.top + (t.wearCount.y - Number(ph.dataset.scroll)) * k;
      const br = b.getBoundingClientRect();
      return { dir: getComputedStyle(b).direction, text: b.textContent, covers: cx > br.left && cx < br.right && cy > br.top && cy < br.bottom };
    }, taps);
    assert.equal(r.text, "+1");
    assert.equal(r.dir, "ltr");
    assert.equal(r.covers, false);
  });
}
