import 'dart:convert';
import 'dart:io';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/heritage/heritage.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/strings.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';
import 'market_test.dart' show openApp, tapKey;

Map<String, Object?> text(String ar, String en) => {'ar': ar, 'en': en};

Map<String, Object?> dress(String key, String ar, String en) => {
      'key': key, 'name': text(ar, en), 'origin': text('أصل $ar', 'Origin of $en'),
      'occasions': text('مناسبات', 'Occasions'), 'how_to_wear': text('ارتداء', 'How it is worn'),
      'sources': [{'title': 'A museum page', 'url': 'https://example.org/$key'}],
    };

Map<String, Object?> content(String version) => {
      'version': version,
      'countries': [
        {'country': 'SD', 'dresses': [dress('jalabiya', 'الجلابية', 'Jalabiya'), dress('toob', 'الثوب السوداني', 'Toob')]},
        {'country': 'JP', 'dresses': [dress('kimono', 'الكيمونو', 'Kimono')]},
        {'country': 'ET', 'dresses': [dress('habesha-kemis', 'الكميس الحبشي', 'Habesha kemis')]},
        {'country': 'PS', 'dresses': [dress('embroidered-thobe', 'الثوب المطرّز', 'Embroidered thobe')]},
      ],
    };

ApiClient apiOn(FakeServer server) =>
    ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1', client: server.client);

void main() {
  final all = HeritageAllOut.fromJson(content('v1'));

  test('H1: alphabetical in the screen\'s language, none put first, found by name', () {
    final en = heritageRows(all.countries, arabic: false);
    expect(en.map((r) => r.country.country), ['ET', 'JP', 'PS', 'SD']);
    expect(en.last.dresses, 'Jalabiya, Toob');
    final ar = heritageRows(all.countries, arabic: true);
    expect(ar.map((r) => r.name).toList(), [...ar.map((r) => r.name)]..sort());
    expect(heritageCountryName('PS', arabic: true), 'فلسطين');
    expect(heritageCountryName('PS', arabic: false), 'Palestine');
    expect(findCountries(ar, 'اثيوبيا').map((r) => r.country.country), ['ET']);
    expect(findCountries(en, ' JAP').map((r) => r.country.country), ['JP']);
    expect(findCountries(en, 'kimono'), isEmpty);
    expect(searchForm('مِصْر'), 'مصر');
  });

  group('the copy on the phone', () {
    final kept = MemoryWardrobeStore();
    setUpAll(() async => kept.putHeritage(jsonEncode(all.toJson())));

    test('is kept from the first answer, and asked for again with its version', () async {
      final server = FakeServer()
        ..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'))
        ..json('GET /v1/heritage/all', 200, content('v2'));
      final store = MemoryWardrobeStore();
      final fresh = await HeritageLibrary(apiOn(server), store).load();
      expect(fresh!.version, 'v2');
      expect(jsonDecode((await store.heritage())!)['version'], 'v2');
      await HeritageLibrary(apiOn(server), store).load();
      expect(server.sent.last.headers['If-None-Match'], '"v2"');
    });

    test('is used when nothing changed (304) or the server cannot be reached', () async {
      final unchanged = FakeServer()
        ..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'))
        ..json('GET /v1/heritage/all', 304, null);
      expect((await HeritageLibrary(apiOn(unchanged), kept).load())!.version, 'v1');
      ApiClient offline() => ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1',
          client: MockClient((_) async => throw const SocketException('unreachable')));
      expect((await HeritageLibrary(offline(), kept).load())!.version, 'v1');
      expect(await HeritageLibrary(offline(), MemoryWardrobeStore()).load(), isNull);
    });
  });

  testWidgets('from the wardrobe: the list, a search, and a country with its sources', (tester) async {
    final server = await openApp(tester, locale: const Locale('ar'));
    server.json('GET /v1/heritage/all', 200, content('v1'));
    final ar = Strings.forLocale(const Locale('ar'));
    await tapKey(tester, 'heritage');
    expect(find.text(ar.heritage('title')), findsOneWidget);
    expect(find.byKey(const Key('heritage-SD')), findsOneWidget);
    expect(find.textContaining(ar.heritageShown(4, 4)), findsOneWidget);

    await tester.enterText(find.byKey(const Key('heritage-search')), 'السودان');
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('heritage-JP')), findsNothing);
    expect(find.textContaining(ar.heritageShown(1, 4)), findsOneWidget);
    await tester.enterText(find.byKey(const Key('heritage-search')), 'لا يوجد');
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('heritage-none')), findsOneWidget);
    await tester.enterText(find.byKey(const Key('heritage-search')), '');
    await tester.pumpAndSettle();

    await tapKey(tester, 'heritage-SD');
    expect(find.byKey(const Key('dress-jalabiya')), findsOneWidget);
    expect(find.byKey(const Key('dress-toob')), findsOneWidget);
    expect(find.text('أصل الجلابية'), findsOneWidget);
    expect(find.text(ar.heritage('sources')), findsNWidgets(2));
    expect(find.textContaining('https://example.org/jalabiya'), findsOneWidget);
  });
}
