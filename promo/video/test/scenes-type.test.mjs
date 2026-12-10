import { test, after } from "node:test";
import assert from "node:assert/strict";
import { greyOnly, openStage, textBoxes } from "../scripts/lib.mjs";
import { SCENES } from "../composition/timeline.js";
import { SITE_URL } from "../composition/copy.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const IDS = ["hook", "problem", "logo", "cta"];
const mid = (id) => { const s = SCENES.find((x) => x.id === id); return (s.start + s.end) / 2; };
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

for (const lang of LANGS) {
  test(`type scenes ${lang}`, async (t) => {
    const s = await openStage(lang);
    opened.push(s);
    const { page } = s;

    await t.test("each scene is drawn, not a placeholder", async () => {
      for (const id of IDS) {
        await page.evaluate((x) => window.seek(x), mid(id));
        assert.ok(await page.evaluate(() => !document.querySelector("#stage").textContent.match(/^(hook|problem|logo|cta)$/)), id);
        assert.ok(await page.locator("#stage *").count() > 2, id);
      }
    });

    await t.test("safe_zone: text stays clear of the platform UI", async () => {
      for (const id of IDS) for (const x of [mid(id), SCENES.find((q) => q.id === id).end - 0.2]) {
        await page.evaluate((v) => window.seek(v), x);
        for (const b of await textBoxes(page)) {
          assert.ok(b.top >= 220 && b.bottom <= 1500, `${id}@${x}: "${b.text}" ${Math.round(b.top)}–${Math.round(b.bottom)}`);
        }
      }
    });

    await t.test("bidi_isolated: URL and Android stay whole", async () => {
      await page.evaluate((v) => window.seek(v), mid("cta"));
      const iso = await page.$$eval("#stage bdi, #stage [dir=ltr]", (els) => els.map((e) => e.textContent.trim()));
      assert.ok(iso.includes(SITE_URL), JSON.stringify(iso));
      assert.ok(iso.includes("Android"), JSON.stringify(iso));
    });

    await t.test("grey_only on hook, logo and cta", async () => {
      // The hook ends grey (its pile of clothes drains as the question lands), so it is checked at its end.
      for (const [id, x] of [["hook", 3.5], ["logo", mid("logo")], ["cta", mid("cta")]]) {
        await page.evaluate((v) => window.seek(v), x);
        const g = await greyOnly(await page.screenshot());
        assert.ok(g.ok, `${id}: channel spread ${g.worst}`);
      }
    });

    await t.test("hook reveals word by word", async () => {
      const shown = async (x) => { await page.evaluate((v) => window.seek(v), x);
        return page.$$eval("#stage .word", (w) => w.filter((e) => Number(getComputedStyle(e).opacity) > 0.5).length); };
      const early = await shown(0.2), late = await shown(3.5);
      assert.ok(early < late && late >= 5, `${early} → ${late}`);
    });
  });
}
