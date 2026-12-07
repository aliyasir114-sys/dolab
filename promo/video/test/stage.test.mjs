import { test, after } from "node:test";
import assert from "node:assert/strict";
import { openStage } from "../scripts/lib.mjs";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

for (const lang of LANGS) {
  test(`stage ${lang}: fonts, direction, deterministic seek`, async () => {
    const s = await openStage(lang);
    opened.push(s);
    const { page } = s;
    assert.equal(await page.evaluate(() => document.documentElement.dir), lang === "ar" ? "rtl" : "ltr");
    assert.ok(await page.evaluate(() => document.fonts.check('700 64px "IBM Plex Sans Arabic"')), "fonts_loaded ar");
    assert.ok(await page.evaluate(() => document.fonts.check('700 64px "Space Grotesk"')), "fonts_loaded en");
    await page.evaluate(() => window.seek(10));
    const fresh = await page.screenshot();
    await page.evaluate(() => window.seek(40));
    await page.evaluate(() => window.seek(10));
    const again = await page.screenshot();
    assert.ok(fresh.equals(again), "seek_deterministic");
  });
}
