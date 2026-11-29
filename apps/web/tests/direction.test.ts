import { test } from "node:test";
import assert from "node:assert/strict";
import { strongClass, textDir } from "../lib/i18n/direction.ts";
import { LTR, RTL, UNICODE_VERSION, WEAK_LETTERS } from "../lib/i18n/bidi-strong.ts";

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
  assert.equal(textDir("، 12"), undefined); // the Arabic comma is CS (weak)
  // ...but the Arabic semicolon and question mark are class AL, strong right-to-left.
  assert.equal(textDir("؛ shirt"), "rtl");
  assert.equal(textDir("؟ shirt"), "rtl");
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

// Cases the earlier approximation (letters by script) got wrong, from comparing it with the
// Unicode data on every code point.
test("right-to-left scripts outside Arabic and Hebrew", () => {
  assert.equal(textDir("\u{10C80}"), "rtl"); // Old Hungarian
  assert.equal(textDir("\u{10D00}"), "rtl"); // Hanifi Rohingya
  assert.equal(textDir("\u{10900}"), "rtl"); // Phoenician
  assert.equal(textDir("\u{1E800}"), "rtl"); // Mende Kikakui
  assert.equal(textDir("\u0640 shirt"), "rtl"); // Arabic tatweel is AL
});

test("class-L characters that are not letters", () => {
  assert.equal(textDir("० قميص"), "ltr"); // Devanagari digit zero is class L
  assert.equal(textDir("Ⅻ قميص"), "ltr"); // Roman numeral
  assert.equal(textDir("\u0903 قميص"), "ltr"); // Devanagari sign visarga (spacing mark)
  assert.equal(textDir("\uE000 قميص"), "ltr"); // private use is class L
});

test("letters that are not strong are skipped", () => {
  assert.equal(textDir("\u02B9 قميص"), "rtl"); // MODIFIER LETTER PRIME is ON
  assert.equal(textDir("\u02C6 shirt"), "ltr");
});

test("text inside an isolate is skipped (rule P2)", () => {
  assert.equal(textDir("\u2067Oxford\u2069 قميص"), "rtl"); // RLI … PDI
  assert.equal(textDir("\u2066قميص\u2069 shirt"), "ltr"); // LRI … PDI
  assert.equal(textDir("\u2068a\u2066b\u2069c\u2069 قميص"), "rtl"); // nested
  assert.equal(textDir("\u2068قميص"), undefined); // unclosed: all of it is inside
  assert.equal(textDir("\u2069 shirt"), "ltr"); // a PDI with no initiator is ignored
});

test("the table is sorted, has no overlaps, and records its Unicode version", () => {
  assert.match(UNICODE_VERSION, /^\d+\.\d+\.\d+$/);
  for (const [name, t] of [["RTL", RTL], ["LTR", LTR], ["WEAK_LETTERS", WEAK_LETTERS]] as const) {
    assert.equal(t.length % 2, 0, name);
    for (let i = 0; i < t.length; i += 2) {
      assert.ok(t[i] <= t[i + 1], `${name} range ${i / 2}`);
      if (i) assert.ok(t[i] > t[i - 1] + 1, `${name} ranges ${i / 2 - 1} and ${i / 2} touch or overlap`);
    }
  }
  assert.equal(strongClass(0x61), "ltr");
  assert.equal(strongClass(0x627), "rtl");
  assert.equal(strongClass(0x661), undefined);
});

test("a letter newer than the table falls back to Unicode's default for its block", () => {
  // Assigned after Unicode 15.1: Garay (right-to-left block) and a Latin letter. Only where this
  // JavaScript engine's own Unicode data knows them as letters.
  for (const [cp, dir] of [[0x10d50, "rtl"], [0xa7cb, "ltr"]] as const) {
    const ch = String.fromCodePoint(cp);
    if (/\p{L}/u.test(ch)) assert.equal(textDir(ch), dir, cp.toString(16));
    else assert.equal(textDir(ch), undefined, cp.toString(16));
  }
});
