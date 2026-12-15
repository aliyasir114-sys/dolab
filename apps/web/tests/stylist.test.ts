import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createApiClient } from "../lib/api/client.ts";
import { dismissOutfit, todaysOutfits, wearOutfit, type Outfit } from "../lib/api/stylist.ts";
import type { Item } from "../lib/api/types.ts";
import { ar, en } from "../lib/i18n/messages.ts";
import { PALETTE_NAMES, outfitBadge, paletteName, reasonTexts } from "../lib/stylist.ts";
import { fakeFetch, json } from "./fake-fetch.ts";

const BASE = "https://api.dolab.test/v1";
const tokens = { get: () => "t", refresh: async () => null };

function item(id: string, name: string): Item {
  return {
    id, name, category: "", primary_color: null, secondary_colors: [], color_confidence: null, color_confirmed: false,
    status: "available", purchase_date: null, purchase_price: null, currency: null, added_at: "2026-10-01T00:00:00Z",
    updated_at: "2026-10-01T00:00:00Z", wear_count: 0, last_worn_at: null, cover_thumb_url: null, version: "1.1",
  };
}

const OUTFIT: Outfit = {
  id: "a".repeat(64),
  items: [item("i1", "قميص أبيض"), item("i2", "بنطلون أسود")],
  complete: false,
  missing: ["feet"],
  reasons: [
    { code: "occasion", occasion: "work" },
    { code: "neutrals" },
    { code: "not_worn_lately", item_id: "i2", days: 90 },
    { code: "not_worn_lately", item_id: "gone", days: 30 },
  ],
};

test("the palette names match the server's palette keys", () => {
  const server = readFileSync(new URL("../../../services/api/app/photo_analysis.py", import.meta.url), "utf8");
  const keys = [...server.matchAll(/^\s+\("([a-z_]+)", "[^"]+", "[^"]+", \(\(/gm)].map((m) => m[1]);
  assert.ok(keys.length > 10);
  assert.deepEqual(Object.keys(PALETTE_NAMES).sort(), [...keys].sort());
  assert.equal(paletteName("light_blue", "ar"), "أزرق فاتح");
  assert.equal(paletteName("unknown", "en"), "unknown");
});

test("the badge says complete, or which pieces are missing", () => {
  assert.equal(outfitBadge(ar, OUTFIT), "تنقصها: حذاء");
  assert.equal(outfitBadge(en, { ...OUTFIT, missing: ["feet", "bottom"] }), "Needs: shoes, a bottom");
  assert.equal(outfitBadge(ar, { ...OUTFIT, complete: true, missing: [] }), ar.stylist.complete);
});

test("reasons become sentences in both languages, and unknown ones are left out", () => {
  assert.deepEqual(reasonTexts(ar, OUTFIT, "ar"), [
    "تناسب العمل.", "ألوان هادئة تتناسق معاً.", "«بنطلون أسود» لم تُلبس منذ 90 يوماً.",
  ]);
  const colours: Outfit = {
    ...OUTFIT,
    reasons: [
      { code: "same_colour", colour: "navy" },
      { code: "one_colour", colour: "red" },
      { code: "not_worn_lately", item_id: "i1", days: 1 },
      { code: "weather" as never },
    ],
  };
  assert.deepEqual(reasonTexts(en, colours, "en"), [
    "Navy ties the pieces together.", "One strong colour (red) with calm colours.", "“قميص أبيض” has not been worn for 1 day.",
  ]);
  assert.deepEqual(reasonTexts(ar, colours, "ar").slice(0, 2), ["لون كحلي يجمع القطع.", "لون بارز واحد (أحمر) مع ألوان هادئة."]);
});

test("the three calls go to the stylist's paths", async () => {
  const f = fakeFetch([
    () => json(200, { day: "2026-12-15", occasion: "travel", outfits: [OUTFIT], left_out: 2 }),
    () => json(200, OUTFIT.items),
    () => json(204, null),
  ]);
  const api = createApiClient({ baseUrl: BASE, tokens, fetch: f.fn });
  const today = await todaysOutfits(api, "travel");
  assert.equal(today.left_out, 2);
  assert.equal(f.sent[0].url, `${BASE}/outfits/today?occasion=travel`);
  assert.equal((await wearOutfit(api, ["i1", "i2"])).length, 2);
  assert.deepEqual([f.sent[1].method, f.sent[1].url, f.sent[1].body], ["POST", `${BASE}/outfits/wear`, { item_ids: ["i1", "i2"] }]);
  await dismissOutfit(api, OUTFIT.id);
  assert.deepEqual([f.sent[2].url, f.sent[2].body], [`${BASE}/outfits/dismiss`, { outfit_id: OUTFIT.id }]);
});
