import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/pending.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/sync/syncer.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'fake_server.dart';

Future<(Syncer, MemoryWardrobeStore)> signedIn(FakeServer server, {int pageSize = 200}) async {
  server.json('POST /v1/auth/login', 200, tokens('a', 'r'));
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore(), client: server.client);
  await api.signIn('me@example.com', 'secret-password');
  final store = MemoryWardrobeStore();
  return (Syncer(api, store, pageSize: pageSize), store);
}

void main() {
  test('pulls every page, sending the cursor it kept', () async {
    final server = FakeServer()
      ..on('GET /v1/sync', (request) {
        final cursor = request.url.queryParameters['cursor'];
        return switch (cursor) {
          null => jsonResponse(page([change(1, 'item', itemJson('a', 'One'))], 'c1', more: true)),
          'c1' => jsonResponse(page([change(2, 'item', itemJson('b', 'Two'))], 'c2')),
          _ => http.Response('{"detail":"unexpected cursor"}', 500),
        };
      });
    final (syncer, store) = await signedIn(server, pageSize: 1);
    expect(await syncer.pull(), SyncOutcome.synced);
    expect((await store.items()).map((i) => i.id), ['a', 'b']);
    expect(await store.cursor(), 'c2');
    expect(server.sent.where((r) => r.url.path == '/v1/sync').map((r) => r.url.queryParameters['limit']), ['1', '1']);
  });

  test('a 410 clears the copy and syncs from scratch', () async {
    var full = 0;
    final server = FakeServer()
      ..on('GET /v1/sync', (request) {
        if (request.url.queryParameters['cursor'] == 'old') {
          return http.Response('{"detail":{"code":"full_sync_required"}}', 410);
        }
        full++;
        return jsonResponse(page([change(5, 'item', itemJson('b', 'Kept'))], 'c5'));
      });
    final (syncer, store) = await signedIn(server);
    await store.apply(pageFrom(page([change(1, 'item', itemJson('gone', 'Deleted meanwhile'))], 'old')));
    expect(await syncer.pull(), SyncOutcome.synced);
    expect(full, 1);
    expect(store.clears, 1);
    expect((await store.items()).map((i) => i.id), ['b']);
  });

  test('without a connection the copy stays as it is', () async {
    final server = FakeServer()..on('GET /v1/sync', (_) => throw http.ClientException('no network'));
    final (syncer, store) = await signedIn(server);
    await store.apply(pageFrom(page([change(1, 'item', itemJson('a', 'Mine'))], 'c1')));
    expect(await syncer.pull(), SyncOutcome.offline);
    expect((await store.items()).map((i) => i.id), ['a']);
    expect(await store.cursor(), 'c1');
  });

  test('two pulls at once are one', () async {
    final server = FakeServer()..json('GET /v1/sync', 200, page([], 'c0'));
    final (syncer, _) = await signedIn(server);
    await Future.wait([syncer.pull(), syncer.pull()]);
    expect(server.sent.where((r) => r.url.path == '/v1/sync').length, 1);
  });

  group('W11: changes made offline', () {
    PendingWrite update(String key, String id, Map<String, Object?> fields, Map<String, Object?> before,
            {String version = '0.1', String at = '2026-12-05T11:00:00Z'}) =>
        PendingWrite(key: key, kind: 'update', itemId: id, fields: fields, baseVersion: version, before: before,
            madeAt: DateTime.parse(at));

    test('are sent oldest first, each with its own key, then the copy is pulled again', () async {
      final server = FakeServer()
        ..json('GET /v1/sync', 200, page([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'))
        ..json('POST /v1/items', 201, itemJson('n1', 'Coat'))
        ..json('PATCH /v1/items/a', 200, {...itemJson('a', 'Linen', version: 2), 'conflicts': <Object?>[]});
      final (syncer, store) = await signedIn(server);
      await store.putPending(PendingWrite(key: 'k1', kind: 'create', itemId: 'n1',
          fields: {'name': 'Coat', 'category': 'coat'}, madeAt: DateTime.parse('2026-12-05T10:00:00Z')));
      await store.putPending(update('k2', 'a', {'name': 'Linen'}, {'name': 'Shirt'}));
      expect(await syncer.pull(), SyncOutcome.synced);
      final writes = server.sent.where((r) => r.method != 'GET' && r.url.path.startsWith('/v1/items')).toList();
      expect(writes.map((r) => '${r.method} ${r.url.path} ${r.headers['Idempotency-Key']}'),
          ['POST /v1/items k1', 'PATCH /v1/items/a k2']);
      expect(jsonDecode(writes[0].body), {'name': 'Coat', 'category': 'coat', 'id': 'n1'});
      expect(jsonDecode(writes[1].body), {'name': 'Linen', 'base_version': '0.1'});
      expect(await store.pending(), isEmpty);
      expect(server.routes.last, 'GET /v1/sync');
      expect(syncer.takeDropped(), isEmpty);
    });

    test('without a connection they wait, in order, for the next sync', () async {
      final server = FakeServer()
        ..json('GET /v1/sync', 200, page([], 'c0'))
        ..on('POST /v1/items', (_) => throw http.ClientException('no network'));
      final (syncer, store) = await signedIn(server);
      await store.putPending(PendingWrite(key: 'k1', kind: 'create', itemId: 'n1', fields: {'name': 'Coat', 'category': 'coat'},
          madeAt: DateTime.parse('2026-12-05T10:00:00Z')));
      await store.putPending(update('k2', 'n1', {'name': 'Wool coat'}, {}));
      expect(await syncer.pull(), SyncOutcome.offline);
      expect((await store.pending()).map((w) => w.key), ['k1', 'k2']);
      expect(server.routes.where((r) => r.startsWith('PATCH')), isEmpty);
    });

    test('a change to an item deleted on the server is dropped and never brings it back', () async {
      final server = FakeServer()..json('GET /v1/sync', 200, page([], 'c0'));
      final (syncer, store) = await signedIn(server);
      await store.putPending(update('k1', 'gone', {'name': 'Old name', 'status': 'laundry'}, {}));
      expect(await syncer.pull(), SyncOutcome.synced);
      expect(server.routes.where((r) => !r.startsWith('GET') && !r.startsWith('POST /v1/auth')), isEmpty);
      expect(await store.pending(), isEmpty);
      expect(await store.items(), isEmpty);
      expect(syncer.takeDropped().map((d) => d.reason), [DropReason.deleted]);
    });

    test('a 404 on sending counts as deleted too', () async {
      final server = FakeServer()
        ..json('GET /v1/sync', 200, page([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'))
        ..json('PATCH /v1/items/a', 404, {'detail': {'code': 'not_found'}});
      final (syncer, store) = await signedIn(server);
      await store.putPending(update('k1', 'a', {'name': 'Linen'}, {'name': 'Shirt'}));
      expect(await syncer.pull(), SyncOutcome.synced);
      expect(await store.pending(), isEmpty);
      expect(syncer.takeDropped().map((d) => (d.itemName, d.reason)), [('Linen', DropReason.deleted)]);
    });

    test('a server error keeps the change to try again', () async {
      final server = FakeServer()
        ..json('GET /v1/sync', 200, page([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'))
        ..json('PATCH /v1/items/a', 503, {'detail': 'busy'});
      final (syncer, store) = await signedIn(server);
      await store.putPending(update('k1', 'a', {'name': 'Linen'}, {'name': 'Shirt'}));
      expect(await syncer.pull(), SyncOutcome.failed);
      expect((await store.pending()).single.key, 'k1');
    });

    test('a reused key means it was saved already: no note, nothing left', () async {
      final server = FakeServer()
        ..json('GET /v1/sync', 200, page([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'))
        ..json('PATCH /v1/items/a', 422, {'detail': {'code': 'idempotency_key_reused'}});
      final (syncer, store) = await signedIn(server);
      await store.putPending(update('k1', 'a', {'name': 'Linen'}, {'name': 'Shirt'}));
      expect(await syncer.pull(), SyncOutcome.synced);
      expect(await store.pending(), isEmpty);
      expect(syncer.takeDropped(), isEmpty);
    });

    test('a 410 starts the copy again and keeps what waits to be sent', () async {
      final server = FakeServer()
        ..on('GET /v1/sync', (_) => http.Response('{"detail":{"code":"full_sync_required"}}', 410))
        ..on('GET /v1/sync', (_) => throw http.ClientException('no network'));
      final (syncer, store) = await signedIn(server);
      await store.apply(pageFrom(page([change(1, 'item', itemJson('a', 'Shirt'))], 'old')));
      await store.putPending(PendingWrite(key: 'k1', kind: 'create', itemId: 'n1', fields: {'name': 'Coat', 'category': 'coat'},
          madeAt: DateTime.parse('2026-12-05T10:00:00Z')));
      expect(await syncer.pull(), SyncOutcome.offline);
      expect(store.clears, 1);
      expect((await store.pending()).single.key, 'k1');
      expect((await store.items()).map((i) => i.id), ['n1']);
    });
  });

  group('W11: the latest change wins between two devices', () {
    final made = DateTime.parse('2026-12-05T11:00:00Z');
    PendingWrite mine(Map<String, Object?> fields, Map<String, Object?> before) => PendingWrite(
        key: 'k', kind: 'update', itemId: 'a', fields: fields, baseVersion: '0.1', before: before, madeAt: made);
    ItemOut server(Map<String, Object?> changed, {int version = 2, String at = '2026-12-05T12:00:00Z'}) =>
        ItemOut.fromJson({...itemJson('a', 'Shirt', version: version), 'updated_at': at, ...changed});

    test('the item has not changed since: everything is sent', () {
      final write = mine({'name': 'Linen', 'status': 'laundry'}, {'name': 'Shirt', 'status': 'available'});
      expect(stillToSend(write, server({}, version: 1)), write.fields);
    });

    test('changed before this change was made: everything is sent', () {
      final write = mine({'name': 'Linen'}, {'name': 'Shirt'});
      expect(stillToSend(write, server({'primary_color': 'blue'}, at: '2026-12-05T10:00:00Z')), write.fields);
    });

    test('a field changed later elsewhere keeps that later value; the rest is sent', () {
      final write = mine({'name': 'Linen', 'status': 'laundry'}, {'name': 'Shirt', 'status': 'available'});
      expect(stillToSend(write, server({'name': 'Cotton'})), {'status': 'laundry'});
    });

    test('every field changed later elsewhere: nothing is sent', () {
      final write = mine({'name': 'Linen'}, {'name': 'Shirt'});
      expect(stillToSend(write, server({'name': 'Cotton'})), isEmpty);
    });
  });
}
