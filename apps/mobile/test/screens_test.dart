import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/sync/syncer.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fake_server.dart';

Future<(Session, FakeServer, MemoryTokenStore)> start(WidgetTester tester, FakeServer server,
    {Locale locale = const Locale('ar'), String? stored}) async {
  final store = MemoryTokenStore()..token = stored;
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: store, client: server.client);
  final wardrobe = MemoryWardrobeStore();
  final session = Session(api, onEnd: wardrobe.clear);
  await tester.pumpWidget(
      DolabApp(session: session, store: wardrobe, syncer: Syncer(api, wardrobe), initialLocale: locale));
  await session.restore();
  await tester.pumpAndSettle();
  return (session, server, store);
}

void main() {
  testWidgets('the sign-in screen is in Arabic, right to left, by default', (tester) async {
    await start(tester, FakeServer());
    expect(find.text('تسجيل الدخول'), findsWidgets);
    expect(find.text('دولابك في جيبك… وأناقتك تبدأ مما تملك.'), findsOneWidget);
    final direction = Directionality.of(tester.element(find.byKey(const Key('submit'))));
    expect(direction, TextDirection.rtl);
  });

  testWidgets('the language switch turns the screen to English, left to right', (tester) async {
    await start(tester, FakeServer());
    await tester.tap(find.text('English'));
    await tester.pumpAndSettle();
    expect(find.text('Sign in'), findsWidgets);
    expect(Directionality.of(tester.element(find.byKey(const Key('submit')))), TextDirection.ltr);
  });

  testWidgets('a wrong password says so, and keeps the person on the screen', (tester) async {
    final server = FakeServer()..json('POST /v1/auth/login', 401, {'detail': 'wrong email or password'});
    await start(tester, server, locale: const Locale('en'));
    await tester.enterText(find.byKey(const Key('email')), 'me@example.com');
    await tester.enterText(find.byKey(const Key('password')), 'nope');
    await tester.tap(find.byKey(const Key('submit')));
    await tester.pumpAndSettle();
    expect(find.text('Wrong email or password.'), findsOneWidget);
    expect(find.byKey(const Key('sign-out')), findsNothing);
  });

  testWidgets('a malformed email is refused before asking the server', (tester) async {
    final server = FakeServer();
    await start(tester, server, locale: const Locale('en'));
    await tester.enterText(find.byKey(const Key('email')), 'not-an-email');
    await tester.tap(find.byKey(const Key('submit')));
    await tester.pumpAndSettle();
    expect(find.text('Enter a valid email address.'), findsOneWidget);
    expect(server.sent, isEmpty);
  });

  testWidgets('signing in opens the app, and signing out comes back', (tester) async {
    final server = FakeServer()
      ..json('POST /v1/auth/login', 200, tokens('a1', 'r1'))
      ..json('POST /v1/auth/logout', 204, null);
    final (_, _, store) = await start(tester, server, locale: const Locale('en'));
    await tester.enterText(find.byKey(const Key('email')), 'me@example.com');
    await tester.enterText(find.byKey(const Key('password')), 'secret-password');
    await tester.tap(find.byKey(const Key('submit')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('summary')), findsOneWidget);
    expect(store.token, 'r1');
    await tester.tap(find.byKey(const Key('sign-out')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('submit')), findsOneWidget);
    expect(store.token, isNull);
  });

  testWidgets('a stored session opens the app at launch', (tester) async {
    final server = FakeServer()..json('POST /v1/auth/refresh', 200, tokens('a2', 'r2'));
    await start(tester, server, stored: 'r1', locale: const Locale('en'));
    expect(find.byKey(const Key('summary')), findsOneWidget);
  });

  testWidgets('registering creates the account in the screen language, then signs in', (tester) async {
    final server = FakeServer()
      ..json('POST /v1/auth/register', 201, {'id': 'u'})
      ..json('POST /v1/auth/login', 200, tokens('a1', 'r1'));
    await start(tester, server);
    await tester.tap(find.byKey(const Key('to-register')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('email')), 'me@example.com');
    await tester.enterText(find.byKey(const Key('password')), 'secret-password');
    await tester.tap(find.byKey(const Key('submit')));
    await tester.pumpAndSettle();
    expect(server.routes.take(2), ['POST /v1/auth/register', 'POST /v1/auth/login']);
    expect(server.sent.first.body, contains('"locale":"ar"'));
    expect(find.byKey(const Key('summary')), findsOneWidget);
  });

  testWidgets('a short password is refused when registering', (tester) async {
    final server = FakeServer();
    await start(tester, server, locale: const Locale('en'));
    await tester.tap(find.byKey(const Key('to-register')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('email')), 'me@example.com');
    await tester.enterText(find.byKey(const Key('password')), 'short');
    await tester.tap(find.byKey(const Key('submit')));
    await tester.pumpAndSettle();
    expect(find.text('The password needs at least 8 characters.'), findsOneWidget);
    expect(server.sent, isEmpty);
  });
}
