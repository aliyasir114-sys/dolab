import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/auth/token_store.dart';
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
}
