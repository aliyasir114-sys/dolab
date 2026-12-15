// Writes lib/market/countries_data.dart: the market's countries with their Arabic and English
// names, the time zones that name a country and the usual currencies (phase 4e). The website's
// lists (apps/web/lib/countries.ts) are the source; the names come from ICU through Node, as the
// website takes them from the browser. Run from apps/mobile: node tool/countries.ts
import { writeFileSync } from "node:fs";
import { COUNTRY_CODES, ZONES, countryName, currencyOf } from "../../web/lib/countries.ts";

const quote = (text: string) => `'${text.replace(/\\/g, "\\\\").replace(/'/g, "\\'")}'`;
const lines = [
  "// Written by tool/countries.ts from apps/web/lib/countries.ts and ICU's names. Do not edit.",
  "",
  "/// Code: [English name, Arabic name] (ISO 3166-1 alpha-2).",
  "const countryNames = <String, List<String>>{",
  ...COUNTRY_CODES.map((code) => `  '${code}': [${quote(countryName(code, "en"))}, ${quote(countryName(code, "ar"))}],`),
  "};",
  "",
  "/// Time zones that name one country.",
  "const zoneCountries = <String, String>{",
  ...Object.entries(ZONES).map(([zone, code]) => `  '${zone}': '${code}',`),
  "};",
  "",
  "/// The usual currency of a country, where it is known.",
  "const countryCurrencies = <String, String>{",
  ...COUNTRY_CODES.filter((code) => currencyOf(code)).map((code) => `  '${code}': '${currencyOf(code)}',`),
  "};",
  "",
];
writeFileSync("lib/market/countries_data.dart", lines.join("\n"));
