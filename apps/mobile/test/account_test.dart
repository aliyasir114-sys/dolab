import 'dart:convert';

import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

const profile = {
  'height_cm': 181.5, 'weight_kg': 77, 'usual_size': 'XL', 'body_shape': 'oval', 'face_shape': null, 'version': '0.3',
};

Future<(FakeServer, MemoryWardrobeStore, MemoryTokenStore, FakeFiles)> openAccount(WidgetTester tester,
    {bool market = false}) async {
  tester.view.physicalSize = const Size(800, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
  final server = FakeServer()
    ..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'))
    ..json('GET /v1/sync', 200, page([change(1, 'item', itemJson('item-1', 'White shirt'))], 'c1'))
    ..json('GET /v1/me/settings', 200,
        {'locale': 'ar', 'timezone': 'UTC', 'version': '0.1', if (market) 'country': 'SS'});
  if (market) server.json('GET /v1/market', 200, {'open': true, 'reviewer': false, 'country': 'SS'});
  final tokenStore = MemoryTokenStore()..token = 'r1';
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: tokenStore, client: server.client);
  final store = MemoryWardrobeStore();
  final files = FakeFiles();
  final session = Session(api, onEnd: store.clear);
  await tester.pumpWidget(DolabApp(
      session: session, services: servicesFor(api, store, files: files), initialLocale: const Locale('en')));
  await session.restore();
  await tester.pumpAndSettle();
  await tester.tap(find.byKey(const Key('account')));
  await tester.pumpAndSettle();
  return (server, store, tokenStore, files);
}

void main() {
  testWidgets('settings are saved with their version', (tester) async {
    final (server, _, _, _) = await openAccount(tester);
    server.json('PATCH /v1/me/settings', 200,
        {'locale': 'ar', 'timezone': 'Africa/Juba', 'version': '0.2', 'conflicts': <Object>[]});
    await tester.enterText(find.byKey(const Key('timezone')), 'Africa/Juba');
    await tester.tap(find.byKey(const Key('save-settings')));
    await tester.pumpAndSettle();
    final patch = server.sent.firstWhere((r) => r.method == 'PATCH');
    expect(jsonDecode(patch.body), {'locale': 'ar', 'timezone': 'Africa/Juba', 'unworn_days': 60, 'base_version': '0.1'});
    expect(patch.headers['Idempotency-Key'], isNotNull);
    expect(find.text('Settings saved.'), findsOneWidget);
  });

  testWidgets('with the market closed the account has no country', (tester) async {
    await openAccount(tester);
    expect(find.byKey(const Key('account-country')), findsNothing);
  });

  testWidgets('the country shows while the market is open, and is saved with the settings', (tester) async {
    final (server, _, _, _) = await openAccount(tester, market: true);
    expect(find.text('South Sudan'), findsOneWidget);
    server.json('PATCH /v1/me/settings', 200,
        {'locale': 'ar', 'timezone': 'UTC', 'country': 'SS', 'version': '0.2', 'conflicts': <Object>[]});
    await tester.ensureVisible(find.byKey(const Key('save-settings')));
    await tester.tap(find.byKey(const Key('save-settings')));
    await tester.pumpAndSettle();
    final patch = server.sent.firstWhere((r) => r.method == 'PATCH');
    expect(jsonDecode(patch.body),
        {'locale': 'ar', 'timezone': 'UTC', 'unworn_days': 60, 'country': 'SS', 'base_version': '0.1'});
  });

  testWidgets('a time zone the server does not know is explained', (tester) async {
    final (server, _, _, _) = await openAccount(tester);
    server.json('PATCH /v1/me/settings', 422, {'detail': [{'msg': 'unknown time zone'}]});
    await tester.enterText(find.byKey(const Key('timezone')), 'Mars/Olympus');
    await tester.tap(find.byKey(const Key('save-settings')));
    await tester.pumpAndSettle();
    expect(find.text('Enter a valid time zone, such as Africa/Khartoum.'), findsOneWidget);
  });

  testWidgets('P9: the profile is read when its screen opens, kept nowhere, and read again next time',
      (tester) async {
    final (server, store, tokenStore, _) = await openAccount(tester);
    server
      ..json('GET /v1/me/profile', 200, profile)
      ..on('PUT /v1/me/profile', (request) => jsonResponse({...jsonDecode(request.body) as Map, 'version': '0.4'}));
    await tester.tap(find.byKey(const Key('open-profile')));
    await tester.pumpAndSettle();
    expect(find.text('181.5'), findsOneWidget);
    expect(find.text('XL'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('size')), 'L');
    await tester.tap(find.byKey(const Key('save-profile')));
    await tester.pumpAndSettle();
    final put = jsonDecode(server.sent.firstWhere((r) => r.method == 'PUT').body) as Map<String, dynamic>;
    expect(put, {'base_version': '0.3', 'height_cm': 181.5, 'weight_kg': 77.0, 'usual_size': 'L',
      'body_shape': 'oval', 'face_shape': null});
    expect(find.text('Saved.'), findsOneWidget);
    // Nothing of it on the device: not in the wardrobe copy, not with the session.
    expect(await store.settings(), isNull);
    expect(tokenStore.token, isNot(contains('181')));
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('open-profile')));
    await tester.pumpAndSettle();
    expect(server.sent.where((r) => r.method == 'GET' && r.url.path == '/v1/me/profile').length, 2);
  });

  testWidgets('a profile changed elsewhere is read again, not overwritten', (tester) async {
    final (server, _, _, _) = await openAccount(tester);
    server
      ..json('GET /v1/me/profile', 200, profile)
      ..json('PUT /v1/me/profile', 409, {'detail': {'code': 'profile_version_conflict', 'version': '0.5'}});
    await tester.tap(find.byKey(const Key('open-profile')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('save-profile')));
    await tester.pumpAndSettle();
    expect(find.textContaining('Your profile was changed elsewhere'), findsOneWidget);
  });

  testWidgets('a height out of range is refused here', (tester) async {
    final (server, _, _, _) = await openAccount(tester);
    server.json('GET /v1/me/profile', 200, profile);
    await tester.tap(find.byKey(const Key('open-profile')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('height')), '20');
    await tester.tap(find.byKey(const Key('save-profile')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('profile-message')), findsOneWidget);
    expect(server.sent.where((r) => r.method == 'PUT'), isEmpty);
  });

  testWidgets('my data goes to the share sheet as a JSON file', (tester) async {
    final (server, _, _, files) = await openAccount(tester);
    server.json('GET /v1/me/export', 200, {'user': {'email': 'me@example.com'}, 'items': <Object>[]});
    await tester.tap(find.byKey(const Key('export')));
    await tester.pumpAndSettle();
    expect(files.shared.single.$2, 'dolab-export.json');
    expect(files.shared.single.$3, 'application/json');
    expect(utf8.decode(files.shared.single.$1), contains('me@example.com'));
  });

  testWidgets('deleting the account asks first, then signs out and clears the device', (tester) async {
    final (server, store, tokenStore, _) = await openAccount(tester);
    server.on('DELETE /v1/me', (_) => http.Response('', 204));
    await tester.tap(find.byKey(const Key('delete-account')));
    await tester.pumpAndSettle();
    expect(find.textContaining('deleted for good and cannot be recovered'), findsOneWidget);
    await tester.tap(find.byKey(const Key('confirm')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('submit')), findsOneWidget); // the sign-in screen
    expect(await store.items(), isEmpty);
    expect(tokenStore.token, isNull);
  });

  testWidgets('when deleting is not possible, nothing changes and the person is told', (tester) async {
    final (server, store, tokenStore, _) = await openAccount(tester);
    server.json('DELETE /v1/me', 503, {'detail': 'deletion is not available right now, try again shortly'});
    await tester.tap(find.byKey(const Key('delete-account')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('confirm')));
    await tester.pumpAndSettle();
    expect(find.text('Deleting is not possible right now. Nothing was deleted; try again shortly.'), findsOneWidget);
    expect((await store.items()).length, 1);
    expect(tokenStore.token, 'r2');
  });

  testWidgets('A7: the password changes, the new pair is kept, and the fields are cleared', (tester) async {
    final (server, _, tokenStore, _) = await openAccount(tester);
    server.json('POST /v1/me/password', 200, tokens('a2', 'r3'));
    await tester.enterText(find.byKey(const Key('current-password')), 'old-secret-1');
    await tester.enterText(find.byKey(const Key('new-password')), 'new-secret-2');
    await tester.tap(find.byKey(const Key('change-password')));
    await tester.pumpAndSettle();
    final post = server.sent.firstWhere((r) => r.url.path == '/v1/me/password');
    expect(jsonDecode(post.body), {'current_password': 'old-secret-1', 'new_password': 'new-secret-2'});
    expect(tokenStore.token, 'r3');
    expect(find.text('Your password has changed, and your other devices have been signed out.'), findsOneWidget);
    expect(find.text('old-secret-1'), findsNothing);
    expect(find.text('new-secret-2'), findsNothing);
  });

  testWidgets('a wrong current password is explained and nothing is kept', (tester) async {
    final (server, _, tokenStore, _) = await openAccount(tester);
    server.json('POST /v1/me/password', 403, {'detail': 'wrong password'});
    await tester.enterText(find.byKey(const Key('current-password')), 'not-it-at-all');
    await tester.enterText(find.byKey(const Key('new-password')), 'new-secret-2');
    await tester.tap(find.byKey(const Key('change-password')));
    await tester.pumpAndSettle();
    expect(find.text('The current password is wrong.'), findsOneWidget);
    expect(tokenStore.token, 'r2');
  });

  testWidgets('a short new password is refused here, before anything is sent', (tester) async {
    final (server, _, _, _) = await openAccount(tester);
    await tester.enterText(find.byKey(const Key('current-password')), 'old-secret-1');
    await tester.enterText(find.byKey(const Key('new-password')), 'short');
    await tester.tap(find.byKey(const Key('change-password')));
    await tester.pumpAndSettle();
    expect(find.text('The password needs at least 8 characters.'), findsOneWidget);
    expect(server.sent.where((r) => r.url.path == '/v1/me/password'), isEmpty);
  });
}
