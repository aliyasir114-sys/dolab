import { test, after } from "node:test";
import assert from "node:assert/strict";
import { greyOnly, openStage, textBoxes } from "../scripts/lib.mjs";
import { SCENES } from "../composition/timeline.js";
import { COPY } from "../composition/copy.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const at = (id, p) => { const s = SCENES.find((x) => x.id === id); return s.start + p * (s.end - s.start); };
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

const ORDER = {
  snap: ["new-empty", "new-filled", "new-photo", "wardrobe-all"],
  sorted: ["wardrobe-all", "wardrobe-laundry", "wardrobe-stored"],
  story: ["item", "item-worn"],
};

for (const lang of LANGS) {
  test(`app scenes ${lang}`, async (t) => {
    const s = await openStage(lang);
    opened.push(s);
    const { page } = s;
    const seek = (x) => page.evaluate((v) => window.seek(v), x);
    const shot = () => page.$eval("#stage .phone", (e) => e.dataset.shot).catch(() => null); // null: a shot without the phone

    await t.test("phones show the real screens in story order", async () => {
      for (const [id, names] of Object.entries(ORDER)) {
        const seen = [];
        for (let p = 0.02; p < 1; p += 0.02) { await seek(at(id, p)); const n = await shot(); if (n && seen.at(-1) !== n) seen.push(n); }
        assert.deepEqual(seen, names, id);
      }
    });

    await t.test("the camera goes in close on the app (zoom over 1.5 in every app scene)", async () => {
      for (const id of ["snap", "sorted", "story", "insight"]) {
        let best = 0;
        for (let p = 0.02; p < 1; p += 0.04) { await seek(at(id, p)); best = Math.max(best, Number(await page.$eval("#stage .phone", (e) => e.dataset.zoom).catch(() => 0))); }
        assert.ok(best >= 1.5, `${id}: zoom ${best}`);
      }
    });

    await t.test("insight scrolls the dashboard down", async () => {
      await seek(at("insight", 0.1));
      assert.equal(await shot(), "dashboard");
      const y1 = await page.$eval("#stage .phone", (e) => Number(e.dataset.scroll));
      await seek(at("insight", 0.9));
      const y2 = await page.$eval("#stage .phone", (e) => Number(e.dataset.scroll));
      assert.ok(y2 > y1 + 200, `${y1} → ${y2}`);
    });

    await t.test("soon: photos, never app screens; badged; its own elements grey", async () => {
      await seek(at("soon", 0.5));
      assert.equal(await page.$$eval("#stage img", (is) => is.filter((i) => i.src.includes("/shots/")).length), 0);
      assert.equal(await page.$$eval("#stage img", (is) => is.filter((i) => i.src.includes("/supplied/")).length), 3);
      const text = await page.textContent("#stage");
      for (const k of ["soonBadge", "stylist", "tryOn", "heritage"]) assert.ok(text.includes(COPY[lang][k]), k);
      // Photos are content (spec §2); everything else in the frame stays grey.
      await page.$$eval("#stage img", (is) => is.forEach((i) => (i.style.visibility = "hidden")));
      const g = await greyOnly(await page.screenshot());
      assert.ok(g.ok, `spread ${g.worst}`);
    });

    await t.test("safe_zone for captions", async () => {
      for (const id of ["snap", "sorted", "story", "insight", "soon"]) for (const p of [0.5, 0.95]) {
        await seek(at(id, p));
        for (const b of await textBoxes(page)) {
          assert.ok(b.top >= 220 && b.bottom <= 1500, `${id}@${p}: "${b.text}" ${Math.round(b.top)}–${Math.round(b.bottom)}`);
        }
      }
    });
  });
}
