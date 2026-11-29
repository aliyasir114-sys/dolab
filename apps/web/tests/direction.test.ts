import { test } from "node:test";
import assert from "node:assert/strict";
import { textDir } from "../lib/i18n/direction.ts";

test("the first strong letter decides the direction", () => {
  assert.equal(textDir("جلابية بيضاء"), "rtl");
  assert.equal(textDir("White shirt"), "ltr");
  assert.equal(textDir("2 قميص"), "rtl"); // European digits and spaces are not strong
  assert.equal(textDir("- Oxford قميص"), "ltr");
  assert.equal(textDir("ثوب Oxford"), "rtl");
  assert.equal(textDir("שמלה"), "rtl");
  assert.equal(textDir("ﻗﻤﻴﺺ"), "rtl"); // Arabic presentation forms
});

test("Arabic-Indic digits are weak (class AN), not right-to-left letters", () => {
  assert.equal(textDir("١ shirt"), "ltr");
  assert.equal(textDir("١٢٣ قميص"), "rtl");
  assert.equal(textDir("۴ shirt"), "ltr"); // extended Arabic-Indic (Persian) digit
  assert.equal(textDir("١"), undefined);
  assert.equal(textDir("١٢٣٫٥ ٪"), undefined); // Arabic decimal separator and percent sign
  assert.equal(textDir("، ؛ ؟"), undefined); // Arabic comma, semicolon, question mark
  assert.equal(textDir("ًّ shirt"), "ltr"); // combining marks (NSM) are skipped
});

test("explicit direction marks are strong", () => {
  assert.equal(textDir("‏12 shirt"), "rtl"); // RLM
  assert.equal(textDir("؜12 shirt"), "rtl"); // ALM
  assert.equal(textDir("‎١٢ قميص"), "ltr"); // LRM
});

test("no strong character keeps the page's direction", () => {
  assert.equal(textDir(""), undefined);
  assert.equal(textDir("  12 / 3 "), undefined);
  assert.equal(textDir(undefined), undefined);
  assert.equal(textDir(null), undefined);
});
