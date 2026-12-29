import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

final wardrobe = page([
  change(1, 'item', itemJson('a', 'White shirt', added: '2026-12-01T10:00:00Z')),
  change(2, 'item', itemJson('b', 'Black jalabiya', category: 'jalabiya', status: 'laundry', added: '2026-12-02T10:00:00Z')),
  change(3, 'item', itemJson('c', 'Shoes', category: 'shoes', added: '2026-12-03T10:00:00Z')),
], 'c3');

Future<MemoryWardrobeStore> open(WidgetTester tester, FakeServer server, {Locale locale = const Locale('en')}) async {
  server.json('POST /v1/auth/refresh', 200, tokens('a', 'r2'));
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1',
      client: server.client);
  final store = MemoryWardrobeStore();
  final session = Session(api, onEnd: store.clear);
  await tester.pumpWidget(DolabApp(session: session, services: servicesFor(api, store), initialLocale: locale));
  await session.restore();
  await tester.pumpAndSettle();
  return store;
}

void main() {
  testWidgets('the wardrobe shows what the sync brought, with the summary', (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, wardrobe));
    expect(find.text('White shirt'), findsOneWidget);
    expect(find.text('Black jalabiya'), findsOneWidget);
    expect(find.text('3 items in the wardrobe · 2 ready to wear'), findsOneWidget);
  });

  testWidgets('the summary uses the Arabic number forms', (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, wardrobe), locale: const Locale('ar'));
    expect(find.text('3 قطع في الدولاب · 2 متاحة للارتداء'), findsOneWidget);
  });

  testWidgets('a status filter and the search narrow the list', (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, wardrobe));
    await tester.tap(find.byKey(const Key('filter-laundry')));
    await tester.pumpAndSettle();
    expect(find.text('Black jalabiya'), findsOneWidget);
    expect(find.text('White shirt'), findsNothing);
    await tester.tap(find.byKey(const Key('filter-all')));
    await tester.enterText(find.byKey(const Key('search')), 'SHO');
    await tester.pumpAndSettle();
    expect(find.text('Shoes'), findsOneWidget);
    expect(find.text('White shirt'), findsNothing);
    await tester.enterText(find.byKey(const Key('search')), 'nothing like this');
    await tester.pumpAndSettle();
    expect(find.text('No items match your search.'), findsOneWidget);
  });

  testWidgets('offline, the saved copy is shown and the person is told', (tester) async {
    final server = FakeServer()..on('GET /v1/sync', (_) => throw http.ClientException('no network'));
    server.json('POST /v1/auth/refresh', 200, tokens('a', 'r2'));
    final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1',
        client: server.client);
    final store = MemoryWardrobeStore();
    await store.apply(pageFrom(wardrobe));
    final session = Session(api, onEnd: store.clear);
    await tester.pumpWidget(DolabApp(session: session, services: servicesFor(api, store), initialLocale: const Locale('en')));
    await session.restore();
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('offline-note')), findsOneWidget);
    expect(find.text('White shirt'), findsOneWidget);
  });

  testWidgets('an empty wardrobe says so', (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, page([], 'c0')));
    expect(find.byKey(const Key('empty')), findsOneWidget);
  });

  testWidgets("an item's card shows its details from the device's copy", (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, wardrobe));
    await tester.tap(find.text('Black jalabiya'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('item-name')), findsOneWidget);
    expect(find.text('In the laundry'), findsOneWidget);
    expect(find.text('Not worn yet'), findsOneWidget);
    expect(find.byKey(const Key('no-photo')), findsOneWidget);
  });

  testWidgets("signing out clears the device's copy", (tester) async {
    final server = FakeServer()
      ..json('GET /v1/sync', 200, wardrobe)
      ..json('POST /v1/auth/logout', 204, null);
    final store = await open(tester, server);
    await tester.tap(find.byKey(const Key('sign-out')));
    await tester.pumpAndSettle();
    expect(await store.items(), isEmpty);
    expect(await store.cursor(), isNull);
    expect(find.byKey(const Key('submit')), findsOneWidget);
  });
  testWidgets('items not worn lately get a note and their own filter', (tester) async {
    tester.view.physicalSize = const Size(800, 1600);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);
    await open(tester, FakeServer()..json('GET /v1/sync', 200, page([
      change(1, 'settings', {'locale': 'en', 'timezone': 'UTC', 'version': '0.1', 'unworn_days': 30}),
      change(2, 'item', itemJson('a', 'White shirt', added: '2026-09-01T10:00:00Z', worn: '2026-11-01')),
      change(3, 'item', itemJson('b', 'Black jalabiya', added: '2026-09-01T10:00:00Z', status: 'laundry')),
      change(4, 'item', itemJson('c', 'Shoes', added: '2026-12-10T10:00:00Z')),
    ], 'c4')));
    expect(find.text('1 item available and not worn for 30 days or more.'), findsOneWidget);
    await tester.tap(find.byKey(const Key('unworn-show')));
    await tester.pumpAndSettle();
    expect(find.text('White shirt'), findsOneWidget);
    expect(find.text('Shoes'), findsNothing);
    expect(find.text('Black jalabiya'), findsNothing);
    expect(find.byKey(const Key('unworn-note')), findsNothing);
    await tester.tap(find.byKey(const Key('filter-all')));
    await tester.pumpAndSettle();
    expect(find.text('Shoes'), findsOneWidget);
  });

  testWidgets('with the alert off there is no note and no filter', (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, page([
      change(1, 'settings', {'locale': 'en', 'timezone': 'UTC', 'version': '0.1', 'unworn_days': 0}),
      change(2, 'item', itemJson('a', 'White shirt', added: '2026-01-01T10:00:00Z')),
    ], 'c2')));
    expect(find.byKey(const Key('unworn-note')), findsNothing);
    expect(find.byKey(const Key('filter-unworn')), findsNothing);
  });

  testWidgets('the filter says so when every available item was worn lately', (tester) async {
    await open(tester, FakeServer()..json('GET /v1/sync', 200, wardrobe));
    await tester.tap(find.byKey(const Key('filter-unworn')));
    await tester.pumpAndSettle();
    expect(find.text('No available item has gone 60 days without being worn. Well done.'), findsOneWidget);
  });
}
