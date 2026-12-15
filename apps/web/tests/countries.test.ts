import assert from "node:assert/strict";
import { test } from "node:test";
import { COUNTRY_CODES, countryChoices, countryName, currencyOf, guessCountry, isCountry } from "../lib/countries.ts";

test("every country code is two capitals, once", () => {
  assert.equal(new Set(COUNTRY_CODES).size, COUNTRY_CODES.length);
  for (const code of COUNTRY_CODES) assert.match(code, /^[A-Z]{2}$/);
  assert.ok(isCountry("SS") && isCountry("SD"));
  assert.ok(!isCountry("XX") && !isCountry("ss") && !isCountry(null));
});

test("names come in the page's language, sorted by name", () => {
  assert.equal(countryName("SD", "en"), "Sudan");
  assert.equal(countryName("SS", "ar"), "جنوب السودان");
  const names = countryChoices("en").map((c) => c.name);
  assert.deepEqual(names, [...names].sort(new Intl.Collator("en").compare));
  assert.equal(countryChoices("ar").length, COUNTRY_CODES.length);
});

test("the guess prefers the time zone, then a language with a region", () => {
  assert.equal(guessCountry("Africa/Juba", ["en-US"]), "SS");
  assert.equal(guessCountry("Europe/Paris", ["ar-SD", "en"]), "SD");
  assert.equal(guessCountry(undefined, ["ar", "en"]), "");
  assert.equal(guessCountry("UTC", ["not a tag!"]), "");
});

test("the usual currency fills the sell form in where it is known", () => {
  assert.equal(currencyOf("SS"), "SSP");
  assert.equal(currencyOf("SD"), "SDG");
  assert.equal(currencyOf("DE"), "EUR");
  assert.equal(currencyOf("AQ"), "");
  assert.equal(currencyOf(null), "");
});
