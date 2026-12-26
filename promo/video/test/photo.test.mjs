// The photo cut (spec §14): Ali's stills of the cast (same faces throughout), our camera, cards and subtitles; honest
// about what is not built yet, readable, and clear of the platforms' UI. Needs the stills in assets/supplied/ai/
// (out of git); skipped without them.
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { access } from "node:fs/promises";
import path from "node:path";
import { ROOT, greyOnly, openStage, textBoxes } from "../scripts/lib.mjs";
import { DURATION, SCENES } from "../composition/timeline.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const SOON = ["try-on", "occasion", "stylist", "market", "order"];
const PLATES = path.join(ROOT, "assets", "supplied", "ai");
const missing = await access(path.join(PLATES, "cafe-wide.jpg")).then(() => false, () => true);
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

for (const lang of LANGS) {
  test(`photo cut ${lang}`, { skip: missing && "stills not in assets/supplied/ai/" }, async (t) => {
    const s = await openStage(lang, { cut: "photo" });
    opened.push(s);
    const { page } = s;
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const seek = (x) => page.evaluate((v) => window.seek(v), x);
    const plates = () => page.$$eval("#stage .plate", (ps) => ps.map((p) => ({ name: p.dataset.plate, ok: p.querySelector("img").naturalWidth > 0 })));

    await t.test("every scene but the end card is built on the photos, loaded, without errors", async () => {
      for (const sc of SCENES) {
        await seek((sc.start + sc.end) / 2);
        const ps = await plates();
        if (sc.id === "cta") { assert.deepEqual(ps, []); continue; }
        assert.ok(ps.length > 0, `${sc.id}: no photo`);
        for (const p of ps) assert.ok(p.ok, `${sc.id}: ${p.name} did not load`);
      }
      assert.deepEqual(errors, []);
    });

    await t.test("every screen of an unbuilt feature carries «قريباً»; real screens are real", async () => {
      const seen = new Set();
      for (let x = 0.25; x < DURATION; x += 0.25) {
        await seek(x);
        const phones = await page.$$eval("#stage .handset", (hs) => hs.map((h) => ({ name: h.dataset.screen, soon: !!h.querySelector(".soon-badge"), real: !!h.querySelector("img.real-screen[src*='/shots/']") })));
        for (const ph of phones) {
          seen.add(ph.name);
          if (SOON.includes(ph.name)) assert.ok(ph.soon, `${ph.name} at ${x}s has no badge`);
          if (ph.name === "wardrobe-all") assert.ok(ph.real, `wardrobe at ${x}s is not the captured screen`);
        }
      }
      for (const n of [...SOON, "wardrobe-all", "browser", "ad"]) assert.ok(seen.has(n), `${n} never shown`);
      for (const x of [78, 82]) { await seek(x); assert.ok(await page.$("#stage .soon-badge"), `delivery at ${x}s`); }
    });

    await t.test("the occasions come in order, on the word", async () => {
      const seq = [];
      for (let x = 48.5; x < 63; x += 0.25) {
        await seek(x);
        const n = (await plates())[0]?.name;
        if (n && seq.at(-1) !== n) seq.push(n);
      }
      assert.deepEqual(seq, ["cafe-khaled", "khaled-formal", "khaled-traditional", "khaled-festive", "cafe-rana", "rana-formal", "rana-traditional", "rana-festive", "rana-special"]);
    });

    await t.test("safe zone: text stays clear of the platform UI", async () => {
      for (const sc of SCENES) for (const x of [sc.start + 0.6, (sc.start + sc.end) / 2, sc.end - 0.3]) {
        await seek(x);
        for (const b of await textBoxes(page)) assert.ok(b.top >= 220 && b.bottom <= 1500, `${sc.id}@${x}: "${b.text}" ${Math.round(b.top)}–${Math.round(b.bottom)}`);
      }
    });

    await t.test("the end card is the same: greys only", async () => {
      await seek(89);
      const g = await greyOnly(await page.screenshot());
      assert.ok(g.ok, `spread ${g.worst}`);
    });
  });
}
