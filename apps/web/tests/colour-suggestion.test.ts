import assert from "node:assert/strict";
import { test } from "node:test";
import type { PhotoAnalysis } from "../lib/api/types.ts";
import { colourFields, colourToFill, confidenceLevel } from "../lib/colour-suggestion.ts";

const NAVY = { key: "navy", name_ar: "كحلي", name_en: "Navy", share: 0.8 };
const WHITE = { key: "white", name_ar: "أبيض", name_en: "White", share: 0.2 };
const reading = (confidence: number | null): PhotoAnalysis => ({
  colors: [NAVY, WHITE], color_confidence: confidence, quality: [], item_separated: true,
});

test("confidence is worded in three levels", () => {
  assert.equal(confidenceLevel(0.9), "high");
  assert.equal(confidenceLevel(0.75), "high");
  assert.equal(confidenceLevel(0.6), "medium");
  assert.equal(confidenceLevel(0.49), "low");
  assert.equal(confidenceLevel(null), "low");
});

test("the main colour fills the field in the screen's language, unless the reading is unsure", () => {
  assert.equal(colourToFill(reading(0.8), "ar"), "كحلي");
  assert.equal(colourToFill(reading(0.8), "en"), "Navy");
  assert.equal(colourToFill(reading(0.3), "en"), null);
  assert.equal(colourToFill({ ...reading(0.8), colors: [] }, "en"), null);
});

test("keeping the main colour saves the reading's confidence and the other colours", () => {
  assert.deepEqual(colourFields("كحلي", reading(0.82), "ar"),
    { color_confirmed: true, color_confidence: 0.82, secondary_colors: ["أبيض"] });
});

test("picking another suggested colour keeps no confidence", () => {
  assert.deepEqual(colourFields("White", reading(0.82), "en"),
    { color_confirmed: true, color_confidence: null, secondary_colors: ["Navy"] });
});

test("a typed colour is confirmed with no confidence", () => {
  assert.deepEqual(colourFields("Teal", reading(0.82), "en"), { color_confirmed: true, color_confidence: null });
});

test("without a reading or a colour nothing is added", () => {
  assert.deepEqual(colourFields("Navy", null, "en"), {});
  assert.deepEqual(colourFields(null, reading(0.82), "en"), {});
});
