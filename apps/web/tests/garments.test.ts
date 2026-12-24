import { test } from "node:test";
import assert from "node:assert/strict";
import { DRAWINGS, HANGER, garmentKey, garmentTone, hangs } from "../lib/garments.ts";
import { ITEM_TYPES } from "../lib/item-types.ts";

test("every quick-pick type has its own drawing", () => {
  for (const type of ITEM_TYPES) {
    assert.ok(DRAWINGS[type.key], type.key);
    for (const name of [type.key, type.ar, type.en, ` ${type.en.toUpperCase()} `]) assert.equal(garmentKey(name), type.key);
  }
  assert.equal(new Set(Object.values(DRAWINGS).map((d) => d.shape)).size, ITEM_TYPES.length + 1);
});

test("a type written without its marks still matches; an unknown one gets the hanger", () => {
  assert.equal(garmentKey("عمة"), "imma");
  for (const type of ["كيلت", "", null, undefined, "constructor"]) assert.equal(garmentKey(type), HANGER);
});

test("only clothes hang on the rail", () => {
  for (const type of ["جلابية", "Dress", "طرحة"]) assert.ok(hangs(type), type);
  for (const type of ["عِمّة", "Shoes", "bag", "كيلت", null]) assert.ok(!hangs(type), String(type));
});

test("the grey follows how light the colour is, in either language", () => {
  assert.equal(garmentTone("أسود"), "dark");
  assert.equal(garmentTone("Navy"), "dark");
  assert.equal(garmentTone("أبيض"), "light");
  assert.equal(garmentTone("light_blue"), "light");
  assert.equal(garmentTone("رمادي"), "mid");
  assert.equal(garmentTone("فستقي"), "mid");
  assert.equal(garmentTone(null), "light");
});
