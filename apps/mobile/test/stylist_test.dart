import 'dart:convert';
import 'dart:io';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/strings.dart';
import 'package:dolab_mobile/stylist/stylist.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

final shirt = itemJson('a', 'White shirt');
final trousers = itemJson('b', 'Black trousers', category: 'trousers');
final jalabiya = itemJson('c', 'Jalabiya', category: 'jalabiya');

Map<String, Object?> outfitJson(String id, List<Map<String, Object?>> items,
        {bool complete = false, List<String> missing = const ['feet'], List<Map<String, Object?>>? reasons}) =>
    {
      'id': id * 64,
      'items': items,
      'complete': complete,
      'missing': missing,
      'reasons': reasons ?? [{'code': 'occasion', 'occasion': 'daily'}],
    };

Map<String, Object?> today(String occasion, List<Object?> outfits, {int leftOut = 0}) =>
    {'day': '2026-12-15', 'occasion': occasion, 'outfits': outfits, 'left_out': leftOut};

Future<void> openStylist(WidgetTester tester, FakeServer server, {Locale locale = const Locale('en')}) async {
  // A tall phone, so every outfit card is built and in view.
  tester.view.physicalSize = const Size(1080, 4000);
  tester.view.devicePixelRatio = 2.5;
  addTearDown(tester.view.reset);
  server.json('POST /v1/auth/refresh', 200, tokens('a', 'r2'));
  server.json('GET /v1/sync', 200, page([], 'c0'));
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1',
      client: server.client);
  final store = MemoryWardrobeStore();
  final session = Session(api, onEnd: store.clear);
  await tester.pumpWidget(DolabApp(session: session, services: servicesFor(api, store), initialLocale: locale));
  await session.restore();
  await tester.pumpAndSettle();
  await tester.tap(find.byKey(const Key('stylist')));
  await tester.pumpAndSettle();
}

void main() {
  final en = Strings.forLocale(const Locale('en'));
  final ar = Strings.forLocale(const Locale('ar'));

  test('reasons become sentences in both languages, and unknown ones are left out', () {
    final outfit = OutfitOut.fromJson(outfitJson('a', [shirt, trousers], reasons: [
      {'code': 'occasion', 'occasion': 'work'},
      {'code': 'same_colour', 'colour': 'navy'},
      {'code': 'one_colour', 'colour': 'light_blue'},
      {'code': 'neutrals'},
      {'code': 'not_worn_lately', 'item_id': 'b', 'days': 90},
      {'code': 'not_worn_lately', 'item_id': 'gone', 'days': 30},
      {'code': 'weather'},
    ]));
    expect(reasonTexts(outfit, en), [
      'Suits work.',
      'Navy ties the pieces together.',
      'One strong colour (light blue) with calm colours.',
      'Calm colours that go together.',
      '“Black trousers” has not been worn for 90 days.',
    ]);
    expect(reasonTexts(outfit, ar), [
      'تناسب العمل.',
      'لون كحلي يجمع القطع.',
      'لون بارز واحد (أزرق فاتح) مع ألوان هادئة.',
      'ألوان هادئة تتناسق معاً.',
      '«Black trousers» لم تُلبس منذ 90 يوماً.',
    ]);
    expect(ar.daysAgo(2), 'يومين');
    expect(ar.daysAgo(5), '5 أيام');
    expect(en.daysAgo(1), '1 day');
  });

  test("the palette names match the server's palette keys", () {
    final server = File('../../services/api/app/photo_analysis.py').readAsStringSync();
    final keys = RegExp(r'^\s+\("([a-z_]+)", "[^"]+", "[^"]+", \(\(', multiLine: true)
        .allMatches(server)
        .map((m) => m.group(1)!)
        .toSet();
    expect(keys.length, greaterThan(10));
    expect(paletteNames.keys.toSet(), keys);
  });

  test('the badge says complete, or which pieces are missing', () {
    expect(outfitBadge(OutfitOut.fromJson(outfitJson('a', [shirt])), ar), 'تنقصها: حذاء');
    expect(outfitBadge(OutfitOut.fromJson(outfitJson('a', [shirt], missing: ['feet', 'bottom'])), en),
        'Needs: shoes, a bottom');
    expect(outfitBadge(OutfitOut.fromJson(outfitJson('a', [jalabiya], complete: true, missing: [])), en),
        'Complete from your wardrobe');
  });

  testWidgets('outfits for the chosen occasion, with why, from the wardrobe screen', (tester) async {
    final answers = [
      today('daily', [
        outfitJson('a', [jalabiya], complete: true, missing: []),
        outfitJson('b', [shirt, trousers]),
      ], leftOut: 2),
      today('work', []),
    ];
    final server = FakeServer()..on('GET /v1/outfits/today', (_) => jsonResponse(answers.removeAt(0)));
    await openStylist(tester, server);
    expect(find.text('Stylist'), findsWidgets);
    expect(find.text('Outfit 1'), findsOneWidget);
    expect(find.text('Complete from your wardrobe'), findsOneWidget);
    expect(find.text('Needs: shoes'), findsOneWidget);
    expect(find.text('• Suits an ordinary day.'), findsNWidgets(2));
    expect(find.byKey(const Key('left-out')), findsOneWidget);
    expect(server.sent.last.url.queryParameters, {'occasion': 'daily'});

    await tester.tap(find.byKey(const Key('occasion-work')));
    await tester.pumpAndSettle();
    expect(server.sent.last.url.queryParameters, {'occasion': 'work'});
    expect(find.byKey(const Key('no-outfits')), findsOneWidget);
  });

  testWidgets('wearing an outfit sends all its items and syncs; not for me sends its id', (tester) async {
    final server = FakeServer();
    final answers = [
      today('daily', [outfitJson('b', [shirt, trousers])]),
      today('daily', [outfitJson('b', [shirt, trousers])]),
      today('daily', []),
    ];
    server.on('GET /v1/outfits/today', (_) => jsonResponse(answers.removeAt(0)));
    server.json('POST /v1/outfits/wear', 200, [shirt, trousers]);
    server.json('POST /v1/outfits/dismiss', 204, null);
    await openStylist(tester, server, locale: const Locale('ar'));

    final syncsBefore = server.routes.where((r) => r == 'GET /v1/sync').length;
    await tester.tap(find.byKey(const Key('outfit-0-wear')));
    await tester.pumpAndSettle();
    final wear = server.sent.firstWhere((r) => r.url.path == '/v1/outfits/wear');
    expect(jsonDecode(wear.body), {'item_ids': ['a', 'b']});
    expect(server.routes.where((r) => r == 'GET /v1/sync').length, syncsBefore + 1);
    expect(find.text('سجّلتُ لبسها اليوم.'), findsOneWidget);

    await tester.tap(find.byKey(const Key('outfit-0-dismiss')));
    await tester.pumpAndSettle();
    final dismiss = server.sent.firstWhere((r) => r.url.path == '/v1/outfits/dismiss');
    expect(jsonDecode(dismiss.body), {'outfit_id': 'b' * 64});
    expect(find.text('لن تظهر لك هذه الإطلالة 30 يوماً.'), findsOneWidget);
    expect(find.byKey(const Key('no-outfits')), findsOneWidget);
  });

  testWidgets('without a connection the screen says the stylist needs one', (tester) async {
    final server = FakeServer()..on('GET /v1/outfits/today', (_) => throw http.ClientException('no network'));
    await openStylist(tester, server);
    expect(find.text(en.needsConnection), findsOneWidget);
  });
}
