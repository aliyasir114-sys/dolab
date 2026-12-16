// The story scenes (spec §13): drawn, honest about what is not built yet, readable, and clear of the platforms' UI.
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { greyOnly, openStage, textBoxes } from "../scripts/lib.mjs";
import { DURATION, SCENES } from "../composition/timeline.js";
import { COPY, SITE_URL } from "../composition/copy.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const SOON = ["try-on", "occasion", "stylist", "market", "order"];
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

for (const lang of LANGS) {
  test(`story scenes ${lang}`, async (t) => {
    const s = await openStage(lang);
    opened.push(s);
    const { page } = s;
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const seek = (x) => page.evaluate((v) => window.seek(v), x);

    await t.test("every scene is drawn, without errors", async () => {
      for (const sc of SCENES) {
        await seek((sc.start + sc.end) / 2);
        assert.equal(await page.$("#stage .caption"), null, `${sc.id}: placeholder`);
        assert.ok(await page.locator("#stage *").count() > 5, sc.id);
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

    await t.test("an outfit for every occasion, changed on the word", async () => {
      const looks = [];
      for (let x = 48.5; x < 63; x += 0.25) {
        await seek(x);
        const l = await page.$eval("#stage .person", (e) => `${e.dataset.who}/${e.dataset.look}`).catch(() => null);
        if (l && looks.at(-1) !== l) looks.push(l);
      }
      assert.deepEqual(looks, ["khaled/date", "khaled/formal", "khaled/traditional", "khaled/festive", "rana/date", "rana/formal", "rana/traditional", "rana/festive", "rana/special"]);
    });

    await t.test("in the café their outfits match", async () => {
      await seek(40);
      assert.deepEqual(await page.$$eval("#stage .person", (ps) => ps.map((p) => `${p.dataset.who}/${p.dataset.look}`).sort()), ["khaled/date", "rana/date"]);
    });

    await t.test("safe zone: text stays clear of the platform UI", async () => {
      for (const sc of SCENES) for (const x of [sc.start + 0.6, (sc.start + sc.end) / 2, sc.end - 0.3]) {
        await seek(x);
        for (const b of await textBoxes(page)) assert.ok(b.top >= 220 && b.bottom <= 1500, `${sc.id}@${x}: "${b.text}" ${Math.round(b.top)}–${Math.round(b.bottom)}`);
      }
    });

    await t.test("the end card: the logo, the URL whole, greys only", async () => {
      await seek(89);
      const iso = await page.$$eval("#stage bdi, #stage [dir=ltr]", (els) => els.map((e) => e.textContent.trim()));
      assert.ok(iso.includes(SITE_URL) && iso.includes("Android"), JSON.stringify(iso));
      assert.ok(await page.$("#stage img[src$='icon.svg']"));
      const text = await page.textContent("#stage");
      for (const k of ["nowAvailable", "comingSoon", "android"]) assert.ok(text.includes(COPY[lang][k].replace("Android", "").trim().slice(0, 12)), k);
      const g = await greyOnly(await page.screenshot());
      assert.ok(g.ok, `spread ${g.worst}`);
    });
  });
}
