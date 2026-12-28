import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';

import '../api/api_client.dart';
import '../local/wardrobe_store.dart';
import '../market/countries.dart';

/// World Heritage (PRD 4.6, H1 and H2; phase 6, notice #210): the countries and their traditional
/// dress, from the reviewed files on the server. The phone keeps the last copy it was sent, so the
/// section reads without a connection; it asks again with the copy's version (If-None-Match), and
/// the server answers 304 when nothing changed.

// Where the section's name for a country differs from the market's list.
const _names = <String, List<String>>{
  'PS': ['Palestine', 'فلسطين'],
};

String heritageCountryName(String code, {required bool arabic}) {
  final own = _names[code];
  return own != null ? own[arabic ? 1 : 0] : countryName(code, arabic: arabic);
}

String inLanguage(HeritageText text, {required bool arabic}) => arabic ? text.ar : text.en;

/// Letters as a search compares them: no case, no Arabic short vowels, alef and ya forms as one.
String searchForm(String text) => text
    .toLowerCase()
    .replaceAll(RegExp('[\u064b-\u065f\u0670\u0640]'), '')
    .replaceAll(RegExp('[أإآٱ]'), 'ا')
    .replaceAll('ى', 'ي')
    .replaceAll('ة', 'ه')
    .trim();

class HeritageRow {
  const HeritageRow(this.country, this.name, this.dresses);
  final HeritageCountry country;
  final String name;
  final String dresses;
}

/// H1: alphabetical by name in the screen's language, no regions, none put first.
List<HeritageRow> heritageRows(List<HeritageCountry> countries, {required bool arabic}) => [
      for (final c in countries)
        HeritageRow(c, heritageCountryName(c.country, arabic: arabic),
            c.dresses.map((d) => inLanguage(d.name, arabic: arabic)).join(arabic ? '، ' : ', ')),
    ]..sort((a, b) => a.name.compareTo(b.name));

/// H1: the search is on the country's name.
List<HeritageRow> findCountries(List<HeritageRow> rows, String query) {
  final q = searchForm(query);
  return q.isEmpty ? rows : rows.where((r) => searchForm(r.name).contains(q)).toList();
}

/// The content, from the server when it can be reached, otherwise the copy on the phone.
class HeritageLibrary {
  HeritageLibrary(this.api, this.store);

  final ApiClient api;
  final WardrobeStore store;

  /// Null only when there is no copy and the server cannot be reached; [ApiError] otherwise.
  Future<HeritageAllOut?> load() async {
    final kept = await _kept();
    try {
      final answer = await api.send('GET', '/v1/heritage/all',
          headers: kept == null ? null : {'If-None-Match': '"${kept.version}"'});
      final fresh = HeritageAllOut.fromJson(answer! as Map<String, dynamic>);
      await store.putHeritage(jsonEncode(fresh.toJson()));
      return fresh;
    } on ApiError catch (error) {
      if (error.status == 304 || (kept != null && error.offline)) return kept;
      if (error.offline) return null;
      rethrow;
    }
  }

  Future<HeritageAllOut?> _kept() async {
    final json = await store.heritage();
    if (json == null) return null;
    try {
      return HeritageAllOut.fromJson(jsonDecode(json) as Map<String, dynamic>);
    } on Object {
      return null; // a copy this version cannot read: asked for again in full
    }
  }
}
