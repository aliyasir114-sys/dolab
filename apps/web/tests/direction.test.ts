import { test } from "node:test";
import assert from "node:assert/strict";
import { textDir } from "../lib/i18n/direction.ts";

test("the first strong letter decides the direction", () => {
  assert.equal(textDir("جلابية بيضاء"), "rtl");
  assert.equal(textDir("White shirt"), "ltr");
  assert.equal(textDir("2 قميص"), "rtl"); // digits and spaces are not strong
  assert.equal(textDir("- Oxford قميص"), "ltr");
  assert.equal(textDir("ثوب Oxford"), "rtl");
  assert.equal(textDir("שמלה"), "rtl");
});

test("no letter yet keeps the page's direction", () => {
  assert.equal(textDir(""), undefined);
  assert.equal(textDir("  12 / 3 "), undefined);
  assert.equal(textDir(undefined), undefined);
  assert.equal(textDir(null), undefined);
});
