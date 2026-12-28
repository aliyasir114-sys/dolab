/**
 * How the website lists the heritage countries (H1): by name in the page's language, alphabetical,
 * with no regions and no country put first, and found by a search on the country's name.
 */
import type { HeritageSummary, HeritageText } from "./api/heritage.ts";
import { countryName } from "./countries.ts";
import type { AppLocale } from "./i18n/messages.ts";

// Where the browser's own name for a country differs from the one this section uses.
const NAMES: Record<string, Record<AppLocale, string>> = {
  PS: { ar: "فلسطين", en: "Palestine" },
};

export function heritageCountryName(code: string, locale: AppLocale): string {
  return NAMES[code]?.[locale] ?? countryName(code, locale);
}

export function inLocale(text: HeritageText, locale: AppLocale): string {
  return text[locale];
}

export type HeritageRow = { country: string; name: string; dresses: string };

/** Letters as a search compares them: no case, no Arabic short vowels, alef and ya forms as one. */
export function searchForm(text: string): string {
  return text
    .toLocaleLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f\u064b-\u065f\u0670\u0640]/g, "")
    .replace(/[أإآٱ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/ة/g, "ه")
    .trim();
}

export function heritageRows(countries: HeritageSummary[], locale: AppLocale): HeritageRow[] {
  return countries
    .map((c) => ({
      country: c.country,
      name: heritageCountryName(c.country, locale),
      dresses: c.dresses.map((d) => d.name[locale]).join(locale === "ar" ? "، " : ", "),
    }))
    .sort((a, b) => a.name.localeCompare(b.name, locale));
}

/** H1: the search is on the country's name. */
export function findCountries(rows: HeritageRow[], query: string): HeritageRow[] {
  const q = searchForm(query);
  return q ? rows.filter((row) => searchForm(row.name).includes(q)) : rows;
}
