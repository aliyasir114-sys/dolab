import 'dart:convert';

import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'fake_server.dart';

ApiClient clientFor(FakeServer server, MemoryTokenStore store) =>
    ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: store, client: server.client);

void main() {
  test('signing in keeps the refresh token in the store and sends the access token', () async {
    final server = FakeServer()
      ..json('POST /v1/auth/login', 200, tokens('a1', 'r1'))
      ..json('GET /v1/me', 200, {'id': 'u'});
    final store = MemoryTokenStore();
    final api = clientFor(server, store);
    await api.signIn('me@example.com', 'secret-password');
    expect(store.token, 'r1');
    await api.send('GET', '/v1/me');
    expect(server.sent.last.headers['Authorization'], 'Bearer a1');
    expect(jsonDecode(server.sent.first.body), {'email': 'me@example.com', 'password': 'secret-password'});
  });

  test('a 401 renews the pair once and sends the request again', () async {
    var calls = 0;
    final server = FakeServer()
      ..json('POST /v1/auth/refresh', 200, tokens('a2', 'r2'))
      ..on('GET /v1/me', (request) {
        calls++;
        return request.headers['Authorization'] == 'Bearer a2'
            ? http.Response('{"id":"u"}', 200)
            : http.Response('{"detail":"expired"}', 401);
      });
    final store = MemoryTokenStore()..token = 'r1';
    final api = clientFor(server, store);
    expect(await api.renew(), isTrue); // a1 is gone after a restart: renew first
    server.sent.clear();
    expect(await api.send('GET', '/v1/me'), {'id': 'u'});
    expect(calls, 1);
    expect(store.token, 'r2');
  });

  test('requests that meet a 401 together wait for one renewal', () async {
    final server = FakeServer()
      ..json('POST /v1/auth/refresh', 200, tokens('a2', 'r2'))
      ..on('GET /v1/items', (request) => request.headers['Authorization'] == 'Bearer a2'
          ? http.Response('[]', 200)
          : http.Response('{"detail":"expired"}', 401));
    final store = MemoryTokenStore()..token = 'r1';
    final api = clientFor(server, store);
    await Future.wait([api.send('GET', '/v1/items'), api.send('GET', '/v1/items'), api.send('GET', '/v1/items')]);
    expect(server.routes.where((r) => r == 'POST /v1/auth/refresh').length, 1);
  });

  test('a refused renewal signs out: the store is cleared and the app is told', () async {
    final server = FakeServer()..json('POST /v1/auth/refresh', 401, {'detail': 'session expired, sign in again'});
    final store = MemoryTokenStore()..token = 'r1';
    var told = false;
    final api = clientFor(server, store)..onSignedOut = () => told = true;
    await expectLater(api.send('GET', '/v1/me'), throwsA(isA<ApiError>().having((e) => e.status, 'status', 401)));
    expect(store.token, isNull);
    expect(told, isTrue);
  });

  test('an unreachable server during renewal keeps the stored token', () async {
    final store = MemoryTokenStore()..token = 'r1';
    final offline = ApiClient(
      baseUrl: Uri.parse('https://api.test'),
      tokens: store,
      client: _Unreachable(),
    );
    await expectLater(offline.renew(), throwsA(isA<ApiError>().having((e) => e.offline, 'offline', isTrue)));
    expect(store.token, 'r1');
    expect(offline.hasAccessToken, isFalse);
  });

  test('an error with a code keeps it', () async {
    final server = FakeServer()
      ..json('POST /v1/auth/login', 200, tokens('a1', 'r1'))
      ..json('PATCH /v1/me/settings', 409, {'detail': {'code': 'stale_generation', 'version': '1.1'}});
    final api = clientFor(server, MemoryTokenStore());
    await api.signIn('me@example.com', 'secret-password');
    await expectLater(
      api.send('PATCH', '/v1/me/settings', json: {'locale': 'en', 'base_version': '0.1'}),
      throwsA(isA<ApiError>().having((e) => e.code, 'code', 'stale_generation')),
    );
  });

  test('signing out ends the session on the server and forgets it here', () async {
    final server = FakeServer()
      ..json('POST /v1/auth/login', 200, tokens('a1', 'r1'))
      ..json('POST /v1/auth/logout', 204, null);
    final store = MemoryTokenStore();
    final api = clientFor(server, store);
    await api.signIn('me@example.com', 'secret-password');
    await api.signOut();
    expect(jsonDecode(server.sent.last.body), {'refresh_token': 'r1'});
    expect(store.token, isNull);
    expect(api.hasAccessToken, isFalse);
  });
}

class _Unreachable extends http.BaseClient {
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async => throw http.ClientException('no network');
}
