import 'dart:convert';

import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/items/photo_source.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

/// A server whose sync answers with what `items` holds now (by id), as the real one would.
class Wardrobe {
  final Map<String, Map<String, Object?>> items = {};
  final List<String> deleted = [];
  int seq = 0;

  void attach(FakeServer server) {
    server.on('GET /v1/sync', (_) {
      final changes = [
        for (final item in items.values) change(++seq, 'item', item),
        for (final id in deleted) change(++seq, 'deleted', {'entity_type': 'item', 'entity_id': id}),
      ];
      return jsonResponse(page(changes, 'c$seq'));
    });
  }
}

Future<(FakeServer, Wardrobe, FakePhotos)> open(WidgetTester tester) async {
  // A tall phone: every button of the item card and the form is on screen at once.
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  final server = FakeServer()..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'));
  final wardrobe = Wardrobe()..attach(server);
  wardrobe.items['item-1'] = itemJson('item-1', 'White shirt');
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1',
      client: server.client);
  final store = MemoryWardrobeStore();
  final photos = FakePhotos();
  final session = Session(api, onEnd: store.clear);
  await tester.pumpWidget(DolabApp(
      session: session, services: servicesFor(api, store, photos: photos), initialLocale: const Locale('en')));
  await session.restore();
  await tester.pumpAndSettle();
  return (server, wardrobe, photos);
}

Future<void> openItem(WidgetTester tester) async {
  await tester.tap(find.text('White shirt'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('adding an item from the wardrobe', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    server.on('POST /v1/items', (request) {
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      wardrobe.items[body['id'] as String] = itemJson(body['id'] as String, body['name'] as String,
          category: body['category'] as String, added: '2026-12-06T10:00:00Z');
      return jsonResponse(wardrobe.items[body['id']], 201);
    });
    await tester.tap(find.byKey(const Key('add-item')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('name')), 'Black jalabiya');
    await tester.enterText(find.byKey(const Key('category')), 'jalabiya');
    await tester.tap(find.byKey(const Key('save')));
    await tester.pumpAndSettle();
    expect(find.text('Item saved.'), findsOneWidget);
    expect(find.text('Black jalabiya'), findsOneWidget);
    final post = server.sent.firstWhere((r) => r.method == 'POST' && r.url.path == '/v1/items');
    expect(jsonDecode(post.body)['status'], 'available');
    expect(post.headers['Idempotency-Key'], isNotNull);
  });

  testWidgets('the form says what is wrong before sending anything', (tester) async {
    final (server, _, _) = await open(tester);
    await tester.tap(find.byKey(const Key('add-item')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('name')), 'Shirt');
    await tester.enterText(find.byKey(const Key('category')), 'shirt');
    await tester.enterText(find.byKey(const Key('currency')), 'SDG');
    await tester.tap(find.byKey(const Key('save')));
    await tester.pumpAndSettle();
    expect(find.text('Enter the price with the currency.'), findsOneWidget);
    expect(server.sent.where((r) => r.method == 'POST' && r.url.path == '/v1/items'), isEmpty);
  });

  testWidgets('editing sends only what changed, with the version', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    server.on('PATCH /v1/items/item-1', (request) {
      wardrobe.items['item-1'] = itemJson('item-1', 'Linen shirt', version: 2);
      return jsonResponse({...wardrobe.items['item-1']!, 'conflicts': <Object>[]});
    });
    await openItem(tester);
    await tester.tap(find.byKey(const Key('edit')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('name')), 'Linen shirt');
    await tester.tap(find.byKey(const Key('save')));
    await tester.pumpAndSettle();
    final patch = server.sent.firstWhere((r) => r.method == 'PATCH');
    expect(jsonDecode(patch.body), {'name': 'Linen shirt', 'base_version': '0.1'});
    expect(find.text('Changes saved.'), findsOneWidget);
    expect(find.byKey(const Key('item-name')), findsOneWidget);
    expect(find.text('Linen shirt'), findsWidgets);
  });

  testWidgets('changing the status, then wearing is refused while not available', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    server.on('PATCH /v1/items/item-1', (_) {
      wardrobe.items['item-1'] = itemJson('item-1', 'White shirt', status: 'laundry', version: 2);
      return jsonResponse({...wardrobe.items['item-1']!, 'conflicts': <Object>[]});
    });
    await openItem(tester);
    await tester.tap(find.byKey(const Key('status-laundry')));
    await tester.pumpAndSettle();
    expect(find.text('Status changed.'), findsOneWidget);
    expect(find.text('In the laundry'), findsOneWidget);
    expect(tester.widget<FilledButton>(find.byKey(const Key('wear'))).onPressed, isNull);
    expect(find.byKey(const Key('status-for_sale')), findsNothing); // only through the market
  });

  testWidgets('wearing it today', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    server.on('POST /v1/items/item-1/wear', (_) {
      wardrobe.items['item-1'] = {...itemJson('item-1', 'White shirt'), 'wear_count': 1, 'last_worn_at': '2026-12-06'};
      return jsonResponse(wardrobe.items['item-1']);
    });
    await openItem(tester);
    await tester.tap(find.byKey(const Key('wear')));
    await tester.pumpAndSettle();
    expect(find.text("Today's wear is recorded."), findsOneWidget);
    expect(find.text('2026-12-06'), findsOneWidget);
  });

  testWidgets('a photo from the gallery is uploaded', (tester) async {
    final (server, _, photos) = await open(tester);
    server.json('POST /v1/items/item-1/photos', 201, {'id': 'p1'});
    await openItem(tester);
    await tester.tap(find.byKey(const Key('add-gallery')));
    await tester.pumpAndSettle();
    expect(photos.asked, [PhotoFrom.gallery]);
    expect(find.text('Photo added.'), findsOneWidget);
    expect(server.sent.where((r) => r.url.path == '/v1/items/item-1/photos' && r.method == 'POST').length, 1);
  });

  testWidgets('deleting asks first, then the item is gone', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    server.on('DELETE /v1/items/item-1', (_) {
      wardrobe.items.remove('item-1');
      wardrobe.deleted.add('item-1');
      return http.Response('', 204);
    });
    await openItem(tester);
    await tester.tap(find.byKey(const Key('delete')));
    await tester.pumpAndSettle();
    expect(find.text('The item, its photos and its history are deleted for good. This cannot be undone.'),
        findsOneWidget);
    await tester.tap(find.byKey(const Key('confirm')));
    await tester.pumpAndSettle();
    expect(find.text('White shirt'), findsNothing);
    expect(find.byKey(const Key('summary')), findsOneWidget);
  });

  testWidgets('without a connection a change says so and changes nothing', (tester) async {
    final (server, _, _) = await open(tester);
    server.on('PATCH /v1/items/item-1', (_) => throw http.ClientException('no network'));
    await openItem(tester);
    await tester.tap(find.byKey(const Key('status-stored')));
    await tester.pumpAndSettle();
    expect(find.text('This needs an internet connection. Try again when you are back online.'), findsOneWidget);
    expect(find.text('Available'), findsOneWidget);
  });
}
