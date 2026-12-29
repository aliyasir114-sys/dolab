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

Future<(FakeServer, Wardrobe, FakePhotos)> open(WidgetTester tester, {String status = 'available'}) async {
  // A tall phone: every button of the item card and the form is on screen at once.
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  final server = FakeServer()..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'));
  final wardrobe = Wardrobe()..attach(server);
  wardrobe.items['item-1'] = {...itemJson('item-1', 'White shirt'), 'status': status};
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

  testWidgets('W11: adding without a connection keeps the item on the device, then sends it', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    var online = false;
    server.on('POST /v1/items', (request) {
      if (!online) throw http.ClientException('no network');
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
    expect(find.text('Item saved on this device. It will be sent when you are back online.'), findsOneWidget);
    expect(find.text('Black jalabiya'), findsOneWidget);
    expect(find.text('jalabiya · Not sent yet'), findsOneWidget);
    expect(find.byKey(const Key('pending-note')), findsOneWidget);

    await tester.tap(find.text('Black jalabiya'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('item-pending')), findsOneWidget);
    expect(tester.widget<FilledButton>(find.byKey(const Key('wear'))).onPressed, isNull);
    await tester.pageBack();
    await tester.pumpAndSettle();

    online = true;
    await tester.drag(find.byKey(const Key('summary')), const Offset(0, 400));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('pending-note')), findsNothing);
    expect(find.text('Black jalabiya'), findsOneWidget);
    final posts = server.sent.where((r) => r.method == 'POST' && r.url.path == '/v1/items').toList();
    expect(posts.map((r) => r.headers['Idempotency-Key']).toSet(), hasLength(1));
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
    expect(find.text("White shirt: Today's wear is recorded."), findsOneWidget);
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

  testWidgets('a listed item takes no new photo, and says why (phase 4h)', (tester) async {
    await open(tester, status: 'for_sale');
    await openItem(tester);
    expect(find.byKey(const Key('photos-listed')), findsOneWidget);
    expect(tester.widget<OutlinedButton>(find.byKey(const Key('add-gallery'))).onPressed, isNull);
    expect(tester.widget<OutlinedButton>(find.byKey(const Key('add-camera'))).onPressed, isNull);
  });

  testWidgets('listed from another device meanwhile: the refused photo says why (phase 4h)', (tester) async {
    final (server, _, _) = await open(tester);
    server.json('POST /v1/items/item-1/photos', 409, {'detail': {'code': 'item_listed', 'message': 'withdraw first'}});
    await openItem(tester);
    await tester.tap(find.byKey(const Key('add-gallery')));
    await tester.pumpAndSettle();
    expect(tester.widget<Text>(find.byKey(const Key('item-message'))).data, contains('withdraw the listing first'));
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

  testWidgets('without a connection wearing says so; a status change waits on the device (W11)', (tester) async {
    final (server, _, _) = await open(tester);
    server
      ..on('PATCH /v1/items/item-1', (_) => throw http.ClientException('no network'))
      ..on('POST /v1/items/item-1/wear', (_) => throw http.ClientException('no network'));
    await openItem(tester);
    await tester.tap(find.byKey(const Key('wear')));
    await tester.pumpAndSettle();
    expect(find.text('This needs an internet connection. Try again when you are back online.'), findsOneWidget);
    expect(find.text('Available'), findsOneWidget);
    await tester.tap(find.byKey(const Key('status-stored')));
    await tester.pumpAndSettle();
    expect(find.text('Change saved on this device. It will be sent when you are back online.'), findsOneWidget);
    expect(find.text('Stored'), findsWidgets);
    expect(find.byKey(const Key('item-pending')), findsOneWidget);
  });

  group('the photo in the add form (phase 2)', () {
    Map<String, Object?> analysis(double confidence, {List<String> quality = const []}) => {
          'colors': [
            {'key': 'navy', 'name_ar': 'كحلي', 'name_en': 'Navy', 'share': 0.8},
            {'key': 'beige', 'name_ar': 'بيج', 'name_en': 'Beige', 'share': 0.2},
          ],
          'color_confidence': confidence,
          'quality': quality,
          'item_separated': true,
        };

    // The photo upload answers for the id the device made, unless [photoFails].
    Future<(FakeServer, Wardrobe, FakePhotos)> openForm(WidgetTester tester, {bool photoFails = false}) async {
      final opened = await open(tester);
      final (server, wardrobe, _) = opened;
      server.on('POST /v1/items', (request) {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        final id = body['id'] as String;
        wardrobe.items[id] = itemJson(id, body['name'] as String);
        if (!photoFails) server.json('POST /v1/items/$id/photos', 201, {'id': 'p'});
        return jsonResponse(wardrobe.items[id], 201);
      });
      await tester.tap(find.byKey(const Key('add-item')));
      await tester.pumpAndSettle();
      return opened;
    }

    TextField colourField(WidgetTester tester) => tester.widget<TextField>(find.byKey(const Key('color')));

    testWidgets('a photo fills the colour, and is saved with the item', (tester) async {
      final (server, _, photos) = await openForm(tester);
      server.json('POST /v1/photos/analyze', 200, analysis(0.83));
      await tester.tap(find.byKey(const Key('form-gallery')));
      await tester.pumpAndSettle();
      expect(photos.asked, [PhotoFrom.gallery]);
      expect(colourField(tester).controller!.text, 'Navy');
      expect(find.text('We suggested the main colour from the photo (high confidence). '
          'If it is wrong, pick another colour or type it.'), findsOneWidget);
      expect(find.bySemanticsLabel('Make Beige the main colour'), findsOneWidget);

      await tester.enterText(find.byKey(const Key('name')), 'Navy thobe');
      await tester.enterText(find.byKey(const Key('category')), 'thobe');
      await tester.tap(find.byKey(const Key('save')));
      await tester.pumpAndSettle();

      final post = server.sent.firstWhere((r) => r.method == 'POST' && r.url.path == '/v1/items');
      final body = jsonDecode(post.body) as Map<String, dynamic>;
      expect(body['primary_color'], 'Navy');
      expect(body['color_confirmed'], true);
      expect(body['color_confidence'], 0.83);
      expect(body['secondary_colors'], ['Beige']);
      final upload = server.sent.where((r) => r.url.path == '/v1/items/${body['id']}/photos');
      expect(upload.length, 1);
      expect(find.text('Item saved.'), findsOneWidget);
      expect(server.routes.indexOf('POST /v1/photos/analyze'), lessThan(server.routes.indexOf('POST /v1/items')));
    });

    testWidgets('a colour the person typed is kept; a chip changes it', (tester) async {
      final (server, _, _) = await openForm(tester);
      server.json('POST /v1/photos/analyze', 200, analysis(0.83));
      await tester.enterText(find.byKey(const Key('color')), 'Dark blue');
      await tester.tap(find.byKey(const Key('form-camera')));
      await tester.pumpAndSettle();
      expect(colourField(tester).controller!.text, 'Dark blue');
      await tester.tap(find.byKey(const Key('colour-beige')));
      await tester.pumpAndSettle();
      expect(colourField(tester).controller!.text, 'Beige');
      expect(tester.widget<ChoiceChip>(find.byKey(const Key('colour-beige'))).selected, isTrue);
    });

    testWidgets('an unsure reading says why and leaves the field empty', (tester) async {
      final (server, _, _) = await openForm(tester);
      server.json('POST /v1/photos/analyze', 200, analysis(0.33, quality: ['too_dark']));
      await tester.tap(find.byKey(const Key('form-gallery')));
      await tester.pumpAndSettle();
      expect(colourField(tester).controller!.text, isEmpty);
      expect(find.text('We are not sure of the colour. Pick one or type it.'), findsOneWidget);
      expect(find.text('• The photo is dark, so the colour may look darker than it is.'), findsOneWidget);
    });

    testWidgets('a photo that cannot be read says so; removing it saves the item without it', (tester) async {
      final (server, _, _) = await openForm(tester);
      server.json('POST /v1/photos/analyze', 415, {'detail': {'code': 'unsupported_image'}});
      await tester.tap(find.byKey(const Key('form-gallery')));
      await tester.pumpAndSettle();
      expect(find.text('Could not read the photo. Type the colour yourself.'), findsOneWidget);
      await tester.tap(find.byKey(const Key('remove-photo')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('form-photo')), findsNothing);
      await tester.enterText(find.byKey(const Key('name')), 'Scarf');
      await tester.enterText(find.byKey(const Key('category')), 'scarf');
      await tester.tap(find.byKey(const Key('save')));
      await tester.pumpAndSettle();
      expect(find.text('Item saved.'), findsOneWidget);
      expect(server.sent.where((r) => r.url.path.endsWith('/photos')), isEmpty);
      final post = server.sent.firstWhere((r) => r.method == 'POST' && r.url.path == '/v1/items');
      expect((jsonDecode(post.body) as Map<String, dynamic>).containsKey('color_confirmed'), isFalse);
    });

    testWidgets('when the photo upload fails the item is still saved, and the person is told', (tester) async {
      final (server, _, _) = await openForm(tester, photoFails: true);
      server.json('POST /v1/photos/analyze', 200, analysis(0.83));
      await tester.tap(find.byKey(const Key('form-gallery')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const Key('name')), 'Navy thobe');
      await tester.enterText(find.byKey(const Key('category')), 'thobe');
      await tester.tap(find.byKey(const Key('save')));
      await tester.pumpAndSettle();
      expect(find.text("Item saved, but the photo could not be uploaded. Add it from the item's page."), findsOneWidget);
      expect(find.text('Navy thobe'), findsOneWidget);
    });
  });

  group('the quick-pick type list (decision D2-Q1)', () {
    ChoiceChip chip(WidgetTester tester, String key) => tester.widget<ChoiceChip>(find.byKey(Key('type-$key')));
    String typed(WidgetTester tester) =>
        tester.widget<TextField>(find.byKey(const Key('category'))).controller!.text;

    testWidgets('one press fills the type when adding, and it is saved', (tester) async {
      final (server, wardrobe, _) = await open(tester);
      server.on('POST /v1/items', (request) {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        wardrobe.items[body['id'] as String] =
            itemJson(body['id'] as String, body['name'] as String, category: body['category'] as String);
        return jsonResponse(wardrobe.items[body['id']], 201);
      });
      await tester.tap(find.byKey(const Key('add-item')));
      await tester.pumpAndSettle();
      expect(find.bySemanticsLabel('Pick the type'), findsOneWidget);
      await tester.enterText(find.byKey(const Key('name')), 'White jalabiya');
      await tester.tap(find.bySemanticsLabel('Set the type to Jalabiya'));
      await tester.pumpAndSettle();
      expect(typed(tester), 'Jalabiya');
      expect(chip(tester, 'jalabiya').selected, isTrue);
      expect(chip(tester, 'shirt').selected, isFalse);
      await tester.ensureVisible(find.byKey(const Key('save')));
      await tester.tap(find.byKey(const Key('save')));
      await tester.pumpAndSettle();
      final post = server.sent.firstWhere((r) => r.method == 'POST' && r.url.path == '/v1/items');
      expect(jsonDecode(post.body)['category'], 'Jalabiya');
    });

    testWidgets('a typed type stays free, and the matching chip shows it', (tester) async {
      await open(tester);
      await tester.tap(find.byKey(const Key('add-item')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const Key('category')), 'Shoes');
      await tester.pump();
      expect(chip(tester, 'shoes').selected, isTrue);
      await tester.enterText(find.byKey(const Key('category')), 'Thobe');
      await tester.pump();
      expect(find.byWidgetPredicate((w) => w is ChoiceChip && w.selected), findsNothing);
    });

    testWidgets('the list is in the edit form too, and sends only the type', (tester) async {
      final (server, wardrobe, _) = await open(tester);
      server.on('PATCH /v1/items/item-1', (request) {
        wardrobe.items['item-1'] = itemJson('item-1', 'Linen shirt', category: 'Jacket', version: 2);
        return jsonResponse({...wardrobe.items['item-1']!, 'conflicts': <Object>[]});
      });
      await openItem(tester);
      await tester.tap(find.byKey(const Key('edit')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('type-jacket')));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.byKey(const Key('save')));
      await tester.tap(find.byKey(const Key('save')));
      await tester.pumpAndSettle();
      final patch = server.sent.firstWhere((r) => r.method == 'PATCH');
      expect(jsonDecode(patch.body), {'category': 'Jacket', 'base_version': '0.1'});
    });
  });
}
