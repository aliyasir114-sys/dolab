import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { SHOTS_DIR, SHOT_NAMES } from "../scripts/lib.mjs";

const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");

function pngSize(buf) {
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

for (const lang of LANGS) {
  test(`every ${lang} screen is captured at phone size`, async () => {
    for (const name of SHOT_NAMES) {
      const file = path.join(SHOTS_DIR, lang, `${name}.png`);
      const { w, h } = pngSize(await readFile(file));
      assert.equal(w, 1170, name);
      if (name === "dashboard") assert.ok(h >= 2532, name);
      else assert.equal(h, 2532, name);
      assert.ok((await stat(file)).size > 30_000, `${name} looks empty`);
    }
    const a = await readFile(path.join(SHOTS_DIR, lang, "item.png"));
    const b = await readFile(path.join(SHOTS_DIR, lang, "item-worn.png"));
    assert.ok(!a.equals(b), "wearing it today changes the item screen");
  });
}
