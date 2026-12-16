/**
 * Countries for the market (phase 4e; notice #173). Ali, 2026-12-15: the market works in the
 * country each person is in. Each person chooses their country once (it can be changed); the
 * market shows them listings from it. Names come from the browser (Intl.DisplayNames), in the
 * page's language. The guess only fills the choice in ahead: the person confirms it.
 */

// ISO 3166-1 alpha-2, every officially assigned code.
export const COUNTRY_CODES = (
  "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV " +
  "BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES " +
  "ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE " +
  "IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY " +
  "MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU " +
  "NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM " +
  "SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE " +
  "VG VI VN VU WF WS YE YT ZA ZM ZW"
).split(" ");

const KNOWN = new Set(COUNTRY_CODES);

export function isCountry(code: string | null | undefined): code is string {
  return typeof code === "string" && KNOWN.has(code);
}

/** The country's name in the page's language, or the code itself where the browser has none. */
export function countryName(code: string, locale: string): string {
  try {
    return new Intl.DisplayNames([locale], { type: "region" }).of(code) ?? code;
  } catch {
    return code;
  }
}

/** Every country, sorted by its name in the page's language. */
export function countryChoices(locale: string): { code: string; name: string }[] {
  const order = new Intl.Collator(locale);
  return COUNTRY_CODES.map((code) => ({ code, name: countryName(code, locale) }))
    .sort((a, b) => order.compare(a.name, b.name));
}

// Each time zone names one country better than a language does (many phones say en-US anywhere).
export const ZONES: Record<string, string> = {
  "Africa/Juba": "SS", "Africa/Khartoum": "SD", "Africa/Cairo": "EG", "Asia/Riyadh": "SA", "Asia/Dubai": "AE",
  "Asia/Qatar": "QA", "Asia/Kuwait": "KW", "Asia/Bahrain": "BH", "Asia/Muscat": "OM", "Asia/Amman": "JO",
  "Asia/Beirut": "LB", "Asia/Damascus": "SY", "Asia/Baghdad": "IQ", "Asia/Aden": "YE", "Asia/Gaza": "PS",
  "Asia/Hebron": "PS", "Africa/Tripoli": "LY", "Africa/Tunis": "TN", "Africa/Algiers": "DZ",
  "Africa/Casablanca": "MA", "Africa/Nouakchott": "MR", "Africa/Mogadishu": "SO", "Africa/Djibouti": "DJ",
  "Africa/Asmara": "ER", "Africa/Addis_Ababa": "ET", "Africa/Nairobi": "KE", "Africa/Kampala": "UG",
  "Africa/Dar_es_Salaam": "TZ", "Africa/Ndjamena": "TD", "Africa/Bangui": "CF", "Africa/Lagos": "NG",
  "Africa/Accra": "GH", "Africa/Johannesburg": "ZA", "Europe/London": "GB", "Europe/Istanbul": "TR",
};

/** A first guess at the person's country from the time zone, then the languages, or "". */
export function guessCountry(timeZone: string | undefined, languages: readonly string[]): string {
  const zoned = timeZone ? ZONES[timeZone] : undefined;
  if (zoned) return zoned;
  for (const language of languages) {
    try {
      const region = new Intl.Locale(language).region;
      if (isCountry(region)) return region;
    } catch {
      // a language tag the browser cannot read
    }
  }
  return "";
}

/** The guess for this browser. */
export function browserCountry(): string {
  if (typeof navigator === "undefined") return "";
  return guessCountry(Intl.DateTimeFormat().resolvedOptions().timeZone, navigator.languages ?? [navigator.language]);
}

const EURO = "AD AT BE CY DE EE ES FI FR GR HR IE IT LT LU LV MC ME MT NL PT SI SK SM VA XK".split(" ");

// The currency a seller there most likely prices in, to fill the sell form in ahead.
const CURRENCIES: Record<string, string> = {
  SS: "SSP", SD: "SDG", EG: "EGP", SA: "SAR", AE: "AED", QA: "QAR", KW: "KWD", BH: "BHD", OM: "OMR",
  JO: "JOD", LB: "LBP", SY: "SYP", IQ: "IQD", YE: "YER", LY: "LYD", TN: "TND", DZ: "DZD", MA: "MAD",
  MR: "MRU", SO: "SOS", DJ: "DJF", ER: "ERN", ET: "ETB", KE: "KES", UG: "UGX", TZ: "TZS", TD: "XAF",
  CF: "XAF", CM: "XAF", CD: "CDF", NG: "NGN", GH: "GHS", ZA: "ZAR", US: "USD", CA: "CAD", GB: "GBP",
  TR: "TRY", IN: "INR", PK: "PKR", AU: "AUD", CN: "CNY", JP: "JPY", CH: "CHF",
  ...Object.fromEntries(EURO.map((code) => [code, "EUR"])),
};

/** The country's usual currency, or "" where it is not known here (the seller types it). */
export function currencyOf(country: string | null | undefined): string {
  return (country && CURRENCIES[country]) || "";
}
