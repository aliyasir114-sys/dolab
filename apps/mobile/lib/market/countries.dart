import 'countries_data.dart';

/// Countries for the market (phase 4e; notice #173). Ali, 2026-12-15: the market works in the
/// country each person is in. Each person chooses their country once (it can be changed); the
/// market shows them listings from it. The same lists as the website (apps/web/lib/countries.ts),
/// written into countries_data.dart by tool/countries.ts. The guess only fills the choice in
/// ahead: the person confirms it.

bool isCountry(String? code) => code != null && countryNames.containsKey(code);

/// The country's name in the screen's language, or its code where this version does not know it.
String countryName(String code, {required bool arabic}) {
  final names = countryNames[code];
  return names == null ? code : names[arabic ? 1 : 0];
}

/// Every country code, sorted by its name in the screen's language.
List<String> countryChoices({required bool arabic}) =>
    countryNames.keys.toList()..sort((a, b) => countryName(a, arabic: arabic).compareTo(countryName(b, arabic: arabic)));

/// A first guess from the account's time zone, then the phone's region, or null.
String? guessCountry(String? timezone, String? region) {
  final zoned = timezone == null ? null : zoneCountries[timezone];
  if (zoned != null) return zoned;
  final upper = region?.toUpperCase();
  return isCountry(upper) ? upper : null;
}

/// The country's usual currency, or '' where it is not known here (the seller types it).
String currencyOf(String? country) => country == null ? '' : countryCurrencies[country] ?? '';
