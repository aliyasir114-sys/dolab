import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/items/ids.dart';
import 'package:dolab_mobile/items/item_form.dart';
import 'package:dolab_mobile/items/item_writer.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/strings.dart';
import 'package:dolab_mobile/sync/syncer.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

Future<ItemWriter> writerFor(FakeServer server, {List<String>? ids, Object? sync}) async {
  server
    ..json('POST /v1/auth/login', 200, tokens('a', 'r'))
    ..json('GET /v1/sync', 200, sync ?? page([], 'c0'));
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore(), client: server.client);
  await api.signIn('me@example.com', 'secret-password');
  final queue = [...?ids];
  return ItemWriter(api, Syncer(api, MemoryWardrobeStore()),
      ids: ids == null ? null : () => queue.removeAt(0), now: () => DateTime.utc(2026, 12, 5, 11));
}

ItemOut shirt({int version = 1}) => ItemOut.fromJson(itemJson('item-1', 'Shirt', version: version));

void main() {
  test('ids are lowercase version-4 UUIDs, as the server wants them', () {
    for (var i = 0; i < 50; i++) {
      expect(newUuid(), matches(RegExp(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$')));
    }
  });

  test('adding names the item on the device, carries a key, then syncs', () async {
    final server = FakeServer()..json('POST /v1/items', 201, itemJson('id-1', 'Shirt'));
    final writer = await writerFor(server, ids: ['id-1', 'key-1']);
    expect(await writer.create({'name': 'Shirt', 'category': 'shirt'}), (id: 'id-1', queued: false));
    final post = server.sent.firstWhere((r) => r.url.path == '/v1/items');
    expect(jsonDecode(post.body), {'name': 'Shirt', 'category': 'shirt', 'id': 'id-1'});
    expect(post.headers['Idempotency-Key'], 'key-1');
    expect(server.routes.last, 'GET /v1/sync');
  });

  test('a dropped connection sends the same write once more, with the same key', () async {
    var tries = 0;
    final server = FakeServer()
      ..on('POST /v1/items', (_) {
        tries++;
        if (tries == 1) throw http.ClientException('connection reset');
        return jsonResponse(itemJson('id-1', 'Shirt'), 201);
      });
    final writer = await writerFor(server, ids: ['id-1', 'key-1']);
    await writer.create({'name': 'Shirt', 'category': 'shirt'});
    final posts = server.sent.where((r) => r.url.path == '/v1/items').toList();
    expect(posts.map((r) => r.headers['Idempotency-Key']), ['key-1', 'key-1']);
  });

  test('a change carries the version it was based on, and says when it replaced another', () async {
    final server = FakeServer()
      ..json('PATCH /v1/items/item-1', 200, {
        ...itemJson('item-1', 'Linen', version: 3),
        'conflicts': [{'field': 'name', 'server_value_replaced': 'Cotton', 'your_value': 'Linen'}],
      });
    final writer = await writerFor(server);
    expect(await writer.update(shirt(version: 2), {'name': 'Linen'}), WriteOutcome.replaced);
    final patch = server.sent.firstWhere((r) => r.method == 'PATCH');
    expect(jsonDecode(patch.body), {'name': 'Linen', 'base_version': '0.2'});
    expect(patch.headers['Idempotency-Key'], isNotNull);
  });

  test('a version from before a restore is not saved: the copy is synced again', () async {
    final server = FakeServer()
      ..json('PATCH /v1/items/item-1', 409, {'detail': {'code': 'stale_generation', 'version': '1.1'}});
    final writer = await writerFor(server);
    expect(await writer.update(shirt(), {'name': 'Linen'}), WriteOutcome.reloaded);
    expect(server.routes.last, 'GET /v1/sync');
  });

  test('a photo goes as multipart, in the field "file", with a key', () async {
    final server = FakeServer()..json('POST /v1/items/item-1/photos', 201, {'id': 'p'});
    final writer = await writerFor(server);
    await writer.addPhoto('item-1', [1, 2, 3], 'shirt.jpg', 'image/jpeg');
    final upload = server.sent.firstWhere((r) => r.url.path.endsWith('/photos'));
    expect(upload.headers['content-type'], startsWith('multipart/form-data'));
    expect(upload.headers['Idempotency-Key'], isNotNull);
    expect(upload.body, contains('name="file"; filename="shirt.jpg"'));
    expect(upload.body, contains('image/jpeg'));
  });

  test('deleting what is already gone counts as done', () async {
    final server = FakeServer()..json('DELETE /v1/items/item-1', 404, {'detail': 'item not found'});
    final writer = await writerFor(server);
    await writer.delete('item-1');
    expect(server.routes.last, 'GET /v1/sync');
  });

  group('W11: without a connection', () {
    http.Response offline(http.Request _) => throw http.ClientException('no network');

    test('a new item is kept on the device with its key and shows at once', () async {
      final server = FakeServer()..on('POST /v1/items', offline);
      final writer = await writerFor(server, ids: ['id-1', 'key-1']);
      expect(await writer.create({'name': 'Shirt', 'category': 'shirt'}), (id: 'id-1', queued: true));
      final waiting = (await writer.store.pending()).single;
      expect((waiting.key, waiting.kind, waiting.itemId), ('key-1', 'create', 'id-1'));
      expect((await writer.store.items()).single.name, 'Shirt');
      expect(await writer.onlyOnDevice('id-1'), isTrue);
    });

    test('a change waits with the version and the values it replaced; a second change joins it', () async {
      final server = FakeServer()..on('PATCH /v1/items/item-1', offline);
      final writer = await writerFor(server, ids: ['key-1'], sync: page([change(1, 'item', itemJson('item-1', 'Shirt'))], 'c1'));
      await writer.syncer.pull();
      expect(await writer.update(shirt(), {'name': 'Linen'}), WriteOutcome.queued);
      final shown = (await writer.store.item('item-1'))!;
      expect(shown.name, 'Linen');
      expect(await writer.update(shown, {'name': 'Linen shirt', 'status': 'laundry'}), WriteOutcome.queued);
      final waiting = (await writer.store.pending()).single;
      expect(waiting.key, 'key-1');
      expect(waiting.baseVersion, '0.1');
      expect(waiting.fields, {'name': 'Linen shirt', 'status': 'laundry'});
      expect(waiting.before, {'name': 'Shirt', 'status': 'available'});
      expect(server.sent.where((r) => r.method == 'PATCH').map((r) => r.headers['Idempotency-Key']).toSet(), {'key-1'});
    });

    test('deleting an item only on the device needs no connection', () async {
      final server = FakeServer()
        ..on('POST /v1/items', offline)
        ..on('DELETE /v1/items/id-1', offline);
      final writer = await writerFor(server, ids: ['id-1', 'key-1']);
      await writer.create({'name': 'Shirt', 'category': 'shirt'});
      await writer.delete('id-1');
      expect(await writer.store.pending(), isEmpty);
      expect(await writer.store.items(), isEmpty);
    });

    test('deleting an item the server has still needs a connection', () async {
      final server = FakeServer()..on('DELETE /v1/items/item-1', offline);
      final writer = await writerFor(server);
      await expectLater(writer.delete('item-1'), throwsA(isA<ApiError>()));
    });
  });

  group('the form is checked as the website checks it', () {
    final s = Strings.forLocale(const Locale('en'));
    final today = DateTime(2026, 12, 6);
    String? problem({String name = 'Shirt', String category = 'shirt', String color = '', String date = '',
            String price = '', String currency = ''}) =>
        readForm(s, name: name, category: category, color: color, date: date, price: price, currency: currency,
            today: today).problem;

    test('name and type are required', () {
      expect(problem(name: '  '), s.required);
      expect(problem(category: ''), s.required);
    });
    test('lengths', () => expect(problem(name: 'x' * 121), contains('120')));
    test('a price has at most two decimals', () {
      expect(problem(price: '12.345'), s.badPrice);
      expect(problem(price: 'abc'), s.badPrice);
      expect(problem(price: '12.50'), isNull);
    });
    test('a currency is 3 Latin letters, with a price', () {
      expect(problem(price: '10', currency: 'SD'), s.badCurrency);
      expect(problem(currency: 'SDG'), s.currencyNeedsPrice);
      expect(problem(price: '10', currency: 'sdg'), isNull);
    });
    test('a date is a real day, not in the future', () {
      expect(problem(date: '2026-02-30'), s.badDate);
      expect(problem(date: '6/12/2026'), s.badDate);
      expect(problem(date: '2026-12-07'), s.futureDate);
      expect(problem(date: '2026-12-06'), isNull);
    });
    test('the fields sent: trimmed, empty ones null, currency in capitals', () {
      final read = readForm(s, name: ' Shirt ', category: 'shirt', color: '', date: '', price: '10',
          currency: 'sdg', today: today);
      expect(read.fields, {
        'name': 'Shirt', 'category': 'shirt', 'primary_color': null, 'purchase_date': null,
        'purchase_price': '10', 'currency': 'SDG',
      });
    });
  });
}
