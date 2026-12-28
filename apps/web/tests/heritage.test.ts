import { test } from "node:test";
import assert from "node:assert/strict";
import { findCountries, heritageCountryName, heritageRows, searchForm } from "../lib/heritage.ts";
import type { HeritageSummary } from "../lib/api/heritage.ts";

const name = (ar: string, en: string) => ({ ar, en });
const COUNTRIES: HeritageSummary[] = [
  { country: "SD", dresses: [{ key: "jalabiya", name: name("الجلابية", "Jalabiya") }, { key: "toob", name: name("الثوب السوداني", "Toob") }] },
  { country: "JP", dresses: [{ key: "kimono", name: name("الكيمونو", "Kimono") }] },
  { country: "EG", dresses: [{ key: "galabeya", name: name("الجلابية", "Galabeya") }] },
  { country: "PS", dresses: [{ key: "embroidered-thobe", name: name("الثوب المطرّز", "Embroidered thobe") }] },
];

test("H1: the countries are in alphabetical order in the page's language, none put first", () => {
  assert.deepEqual(heritageRows(COUNTRIES, "en").map((r) => r.country), ["EG", "JP", "PS", "SD"]);
  const ar = heritageRows(COUNTRIES, "ar");
  assert.deepEqual(ar.map((r) => r.name), [...ar.map((r) => r.name)].sort((a, b) => a.localeCompare(b, "ar")));
  assert.equal(ar.find((r) => r.country === "SD")?.dresses, "الجلابية، الثوب السوداني");
  assert.equal(heritageRows(COUNTRIES, "en").find((r) => r.country === "SD")?.dresses, "Jalabiya, Toob");
});

test("the section's own name is used where the browser's differs", () => {
  assert.equal(heritageCountryName("PS", "ar"), "فلسطين");
  assert.equal(heritageCountryName("PS", "en"), "Palestine");
});

test("H1: the search is on the country's name, with alef forms and case set aside", () => {
  const rows = heritageRows(COUNTRIES, "en");
  assert.deepEqual(findCountries(rows, " jap").map((r) => r.country), ["JP"]);
  assert.deepEqual(findCountries(rows, "").length, 4);
  assert.deepEqual(findCountries(rows, "kimono"), []);
  assert.equal(searchForm("إثيوبيا"), searchForm("اثيوبيا"));
  assert.equal(searchForm("مِصْر"), "مصر");
});
