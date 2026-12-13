import { test } from "node:test";
import assert from "node:assert/strict";
import { ITEM_TYPES, typeName } from "../lib/item-types.ts";

test("every type has a key and a name in both languages, short enough for the type field", () => {
  const keys = new Set<string>();
  for (const type of ITEM_TYPES) {
    assert.match(type.key, /^[a-z]+$/);
    assert.ok(!keys.has(type.key), `duplicate ${type.key}`);
    keys.add(type.key);
    for (const name of [type.ar, type.en]) {
      assert.ok(name.trim() !== "" && name.length <= 60, `${type.key}: ${name}`);
    }
  }
});

test("names are unique in each language, so the pressed button is never ambiguous", () => {
  for (const locale of ["ar", "en"] as const) {
    const names = ITEM_TYPES.map((t) => typeName(t, locale));
    assert.equal(new Set(names).size, names.length);
  }
});

test("the name follows the screen language", () => {
  const jalabiya = ITEM_TYPES.find((t) => t.key === "jalabiya")!;
  assert.equal(typeName(jalabiya, "ar"), "جلابية");
  assert.equal(typeName(jalabiya, "en"), "Jalabiya");
});
