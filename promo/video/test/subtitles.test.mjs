import { test, after } from "node:test";
import assert from "node:assert/strict";
import { openStage } from "../scripts/lib.mjs";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { ROOT } from "../scripts/lib.mjs";
import { NARRATION, subChunks } from "../composition/narration.js";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");
const opened = [];
after(async () => { for (const s of opened) await s.close(); });

const box = (page) => page.evaluate(() => {
  const e = document.querySelector("#stage .subtitle");
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, text: e.textContent, speaker: e.dataset.speaker };
});

for (const lang of LANGS) {
  test(`subtitles ${lang}`, async (t) => {
    const s = await openStage(lang);
    opened.push(s);
    const { page } = s;
    const lines = NARRATION[lang];

    await t.test("follow the voice, clear of the platform UI", async () => {
      for (const l of lines) {
        await page.evaluate((v) => window.seek(v), l.at + 0.3);
        const b = await box(page);
        if (l.sub === false) { assert.equal(b, null, `${l.id} is already on screen`); continue; }
        assert.ok(b, `${l.id}: no subtitle`);
        assert.ok(l.text.startsWith(b.text.split(" ")[0]), `${l.id}: "${b.text}"`);
        assert.equal(b.speaker, l.speaker);
        // The opening split screen puts Rana's words in her own (top) half, above the line between the two rooms.
        const band = l.scene === "chaos" && l.speaker === "rana" ? [700, 960] : [1300, 1500];
        assert.ok(b.top >= band[0] && b.bottom <= band[1], `${l.id}: ${Math.round(b.top)}–${Math.round(b.bottom)}`);
        assert.ok(b.left >= 40 && b.right <= 1040, `${l.id}: ${Math.round(b.left)}–${Math.round(b.right)}`);
        assert.ok(b.bottom - b.top <= 100, `${l.id}: "${b.text}" wraps (${Math.round(b.bottom - b.top)} px)`);
      }
    });

    await t.test("every chunk fits on one line", async () => {
      const timing = JSON.parse(await readFile(path.join(ROOT, "assets", "voice", lang, "timing.json"), "utf8"));
      for (const l of lines.filter((x) => x.sub !== false)) for (const c of subChunks(l, timing[l.id])) {
        await page.evaluate((v) => window.seek(v), (c.from + c.to) / 2);
        const b = await box(page);
        assert.equal(b?.text, c.text, l.id);
        assert.ok(b.bottom - b.top <= 100, `"${c.text}" wraps`);
      }
    });

    await t.test("none between lines", async () => {
      await page.evaluate((v) => window.seek(v), 30);
      assert.equal(await box(page), null);
    });

    await t.test("the speaker's name sits above the words", async () => {
      const { COPY } = await import("../composition/copy.js");
      for (const l of lines.filter((x) => x.sub !== false)) {
        await page.evaluate((v) => window.seek(v), l.at + 0.3);
        const who = await page.$eval("#stage .speaker", (e) => ({ text: e.textContent, bottom: e.getBoundingClientRect().bottom, top: e.getBoundingClientRect().top }));
        assert.equal(who.text, COPY[lang].names[l.speaker], l.id);
        assert.ok(who.bottom <= (await box(page)).top && who.top >= 220, l.id);
      }
    });
  });
}
