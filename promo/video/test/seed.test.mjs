import { test } from "node:test";
import assert from "node:assert/strict";
import { api, apiUp, readManifest } from "../scripts/lib.mjs";
import { seed } from "../scripts/seed.mjs";

// Arabic first (Ali, 2026-12-07); set PROMO_LANGS=ar,en for both.
const LANGS = (process.env.PROMO_LANGS ?? "ar").split(",");

for (const lang of LANGS) {
  test(`seed ${lang} twice gives the manifest's wardrobe once`, { skip: !(await apiUp()) && "API not running" }, async () => {
    await seed(lang);
    const { token } = await seed(lang);
    const m = await readManifest();
    const { data } = await api("/items?limit=100", { token });
    const items = data.items ?? data;
    assert.equal(items.length, 12);
    const byName = new Map(items.map((i) => [i.name, i]));
    for (const e of m) {
      const it = byName.get(e[`name_${lang}`]);
      assert.ok(it, e[`name_${lang}`]);
      assert.equal(it.status, e.status);
      const photos = (await api(`/items/${it.id}/photos`, { token })).data;
      assert.equal((photos.photos ?? photos).length, 1);
    }
    const dash = (await api("/me/dashboard", { token })).data;
    assert.equal(dash.total_items, 12);
    assert.ok(dash.usage_ratio > 0 && dash.usage_ratio < 1, `usage_ratio ${dash.usage_ratio}`);
    assert.ok(dash.worn_this_month > 0);
    assert.ok(Object.keys(dash.colors).length >= 6);
  });
}
