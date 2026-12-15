import 'dart:convert';

import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/market/market.dart';
import 'package:dolab_mobile/strings.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

Map<String, Object?> listingJson(String id, String title,
        {String kind = 'used', String type = 'shirt', String? step, String? reason, bool mine = false, String? itemId}) =>
    {
      'id': id, 'title': title, 'description': null, 'price': '25.00', 'currency': 'SSP', 'size': 'M',
      'kind': kind, 'type': type, 'colour': 'white', 'photos': <Object?>[], 'published_at': null, 'mine': mine,
      'item_id': itemId, 'review_status': step, 'reject_reason': reason, 'created_at': '2026-12-15T09:00:00Z',
    };

/// The app signed in, with the market open or closed for this account.
Future<FakeServer> openApp(WidgetTester tester,
    {bool open = true, bool reviewer = false, List<Object?> items = const [], Locale locale = const Locale('en')}) async {
  // A tall phone, so every part of a screen is built and in view.
  tester.view.physicalSize = const Size(1080, 4400);
  tester.view.devicePixelRatio = 2.5;
  addTearDown(tester.view.reset);
  final server = FakeServer()
    ..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'))
    ..json('GET /v1/sync', 200, page([for (final (i, item) in items.indexed) change(i + 1, 'item', item)], 'c1'))
    ..json('GET /v1/market', 200, {'open': open, 'reviewer': reviewer});
  final api = ApiClient(baseUrl: Uri.parse('https://api.test'), tokens: MemoryTokenStore()..token = 'r1',
      client: server.client);
  final store = MemoryWardrobeStore();
  final session = Session(api, onEnd: store.clear);
  await tester.pumpWidget(DolabApp(session: session, services: servicesFor(api, store), initialLocale: locale));
  await session.restore();
  await tester.pumpAndSettle();
  return server;
}

Future<void> tapKey(WidgetTester tester, String key) async {
  await tester.ensureVisible(find.byKey(Key(key)));
  await tester.tap(find.byKey(Key(key)));
  await tester.pumpAndSettle();
}

Map<String, dynamic> bodyOf(FakeServer server, String route) =>
    jsonDecode(server.sent.lastWhere((r) => '${r.method} ${r.url.path}' == route).body) as Map<String, dynamic>;

void main() {
  final en = Strings.forLocale(const Locale('en'));
  final ar = Strings.forLocale(const Locale('ar'));

  group('checking a listing as the server does', () {
    test('a title, a price above zero and a three-letter currency are needed', () {
      final errors = validateListing(ListingForm(title: '  ', price: '0', currency: 'SS'), en);
      expect(errors['title'], en.required);
      expect(errors['price'], en.market('priceError'));
      expect(errors['currency'], en.market('currencyError'));
      expect(validateListing(ListingForm(title: 'Shirt', price: '1.234', currency: 'SSP'), en)['price'],
          en.market('priceError'));
      expect(validateListing(ListingForm(title: 'Shirt', price: '12.5', currency: 'ssp'), en), isEmpty);
    });

    test('lengths follow the server limits', () {
      final errors = validateListing(
          ListingForm(title: 'x' * 81, price: '1', currency: 'USD', size: 's' * 21, description: 'd' * 501), en);
      expect(errors.keys, containsAll(['title', 'size', 'description']));
      expect(errors['title'], en.tooLongMax(80));
    });

    test('the body is trimmed, the currency upper case, and empty fields left out', () {
      final body = listingBody('item-1',
          ListingForm(title: ' Shirt ', price: ' 25 ', currency: 'ssp', size: ' ', description: '', kind: 'new'));
      expect(body, {'item_id': 'item-1', 'title': 'Shirt', 'price': '25', 'currency': 'SSP', 'kind': 'new'});
    });

    test('only an available or stored item can be sold', () {
      expect(canSell('available'), isTrue);
      expect(canSell('stored'), isTrue);
      expect(canSell('laundry'), isFalse);
      expect(canSell('for_sale'), isFalse);
    });

    test("the automatic check's reason is worded in both languages", () {
      const reason = "the item's type is not on the quick-pick list, so it cannot be checked as clothing; pick a type";
      expect(rejectText(reason, ar), ar.market('notClothing'));
      expect(rejectText(reason, en), en.market('notClothing'));
      expect(rejectText('Blurry photos', en), 'Blurry photos');
    });

    test('every market word is in both languages', () {
      for (final key in ['title', 'closed', 'sell', 'confirm', 'withdraw', 'review', 'rejectReasonNeeded']) {
        expect(ar.market(key), isNot('market.$key'));
        expect(en.market(key), isNot('market.$key'));
      }
      for (final k in listingKinds) {
        expect(ar.marketKind(k), isNot('market.kind.$k'));
      }
      for (final step in [...openSteps, 'rejected', 'withdrawn']) {
        expect(en.marketStep(step), isNot('market.step.$step'));
      }
    });
  });

  testWidgets('with the market closed nothing about it shows', (tester) async {
    await openApp(tester, open: false, items: [itemJson('a', 'White shirt')]);
    expect(find.byKey(const Key('market')), findsNothing);
    await tester.tap(find.text('White shirt'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('sell')), findsNothing);
  });

  testWidgets('the market lists, searches by word and condition, and opens a listing', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 200, [listingJson('l1', 'Linen shirt'), listingJson('l2', 'Old toob', kind: 'heritage', type: 'toob')]);
    server.json('GET /v1/listings/l1', 200, listingJson('l1', 'Linen shirt'));
    await tapKey(tester, 'market');
    expect(find.text('Linen shirt'), findsOneWidget);
    expect(find.text('25.00 SSP'), findsNWidgets(2));
    expect(find.text('Heritage · Toob · M'), findsOneWidget);
    expect(find.byKey(const Key('market-review')), findsNothing);

    await tester.enterText(find.byKey(const Key('market-q')), ' linen ');
    await tapKey(tester, 'market-kind-used');
    final search = server.sent.lastWhere((r) => r.url.path == '/v1/listings');
    expect(search.url.queryParameters, {'q': 'linen', 'kind': 'used', 'offset': '0', 'limit': '50'});

    await tester.tap(find.text('Linen shirt'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('listing-title')), findsOneWidget);
    expect(find.text(en.market('contactSoon')), findsOneWidget);
    expect(find.byKey(const Key('listing-withdraw')), findsNothing);
  });

  testWidgets('putting an item up for sale sends the form, then shows the listing', (tester) async {
    final server = await openApp(tester, items: [itemJson('a', 'White shirt')]);
    server.json('POST /v1/listings', 201, listingJson('l1', 'White shirt', step: 'auto_checked', mine: true, itemId: 'a'));
    server.json('GET /v1/listings/l1', 200, listingJson('l1', 'White shirt', step: 'auto_checked', mine: true, itemId: 'a'));
    await tester.tap(find.text('White shirt'));
    await tester.pumpAndSettle();
    await tapKey(tester, 'sell');
    expect(find.text(en.marketItem('White shirt')), findsOneWidget);

    await tapKey(tester, 'sell-send');
    expect(find.text(en.market('priceError')), findsNothing);
    expect(find.text(en.required), findsNWidgets(2)); // price and currency
    expect(server.routes, isNot(contains('POST /v1/listings')));

    await tester.enterText(find.byKey(const Key('sell-price')), '25');
    await tester.enterText(find.byKey(const Key('sell-currency')), 'ssp');
    await tester.enterText(find.byKey(const Key('sell-size')), 'M');
    await tapKey(tester, 'sell-kind-new');
    await tapKey(tester, 'sell-send');
    expect(bodyOf(server, 'POST /v1/listings'),
        {'item_id': 'a', 'title': 'White shirt', 'price': '25', 'currency': 'SSP', 'size': 'M', 'kind': 'new'});
    expect(find.text(en.market('sent')), findsOneWidget);
    expect(find.text(en.marketStep('auto_checked')), findsOneWidget);
    expect(find.byKey(const Key('listing-withdraw')), findsOneWidget);
    expect(find.byKey(const Key('listing-confirm')), findsNothing);
  });

  testWidgets('an item whose type is not on the quick list is refused, and told why', (tester) async {
    final server = await openApp(tester, items: [itemJson('a', 'Odd thing', category: 'gadget')], locale: const Locale('ar'));
    server.json('POST /v1/listings', 201, listingJson('l1', 'Odd thing', type: 'unknown', step: 'rejected', mine: true,
        reason: "the item's type is not on the quick-pick list, so it cannot be checked as clothing; pick a type"));
    await tester.tap(find.text('Odd thing'));
    await tester.pumpAndSettle();
    await tapKey(tester, 'sell');
    await tester.enterText(find.byKey(const Key('sell-price')), '10');
    await tester.enterText(find.byKey(const Key('sell-currency')), 'USD');
    await tapKey(tester, 'sell-send');
    expect(find.text(ar.market('notClothing')), findsOneWidget);
    expect(find.byKey(const Key('sell-send')), findsOneWidget);
  });

  testWidgets('a reviewed listing is confirmed, then withdrawn after asking', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/listings/mine', 200, [listingJson('l1', 'White shirt', step: 'content_reviewed', mine: true, itemId: 'a')]);
    server.json('GET /v1/listings/l1', 200, listingJson('l1', 'White shirt', step: 'content_reviewed', mine: true, itemId: 'a'));
    server.json('POST /v1/listings/l1/confirm', 200, listingJson('l1', 'White shirt', step: 'published', mine: true, itemId: 'a'));
    server.json('POST /v1/listings/l1/withdraw', 200, listingJson('l1', 'White shirt', step: 'withdrawn', mine: true, itemId: 'a'));
    await tapKey(tester, 'market');
    expect(find.byKey(const Key('market-none')), findsOneWidget);
    await tapKey(tester, 'my-listings');
    expect(find.byKey(const Key('listing-l1-step')), findsOneWidget);
    await tester.tap(find.text('White shirt'));
    await tester.pumpAndSettle();

    await tapKey(tester, 'listing-confirm');
    expect(server.routes, contains('POST /v1/listings/l1/confirm'));
    expect(find.text(en.market('confirmed')), findsOneWidget);
    expect(find.text(en.marketStep('published')), findsOneWidget);

    await tapKey(tester, 'listing-withdraw');
    expect(find.text(en.market('withdrawBody')), findsOneWidget);
    await tapKey(tester, 'withdraw-sure');
    expect(server.routes, contains('POST /v1/listings/l1/withdraw'));
    expect(find.text(en.market('withdrawn')), findsOneWidget);
    expect(find.byKey(const Key('listing-withdraw')), findsNothing);
  });

  testWidgets('a reviewer rejects only with a reason, and approves', (tester) async {
    final server = await openApp(tester, reviewer: true);
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/admin/reviews', 200, [listingJson('l1', 'Linen shirt', step: 'auto_checked')]);
    server.json('POST /v1/admin/reviews/l1', 200, listingJson('l1', 'Linen shirt', step: 'rejected'));
    await tapKey(tester, 'market');
    await tapKey(tester, 'market-review');
    expect(find.byKey(const Key('review-l1')), findsOneWidget);

    await tapKey(tester, 'review-l1-reject');
    expect(find.text(en.market('rejectReasonNeeded')), findsOneWidget);
    expect(server.routes, isNot(contains('POST /v1/admin/reviews/l1')));

    await tester.enterText(find.byKey(const Key('review-l1-reason')), ' Blurry photos ');
    await tapKey(tester, 'review-l1-reject');
    expect(bodyOf(server, 'POST /v1/admin/reviews/l1'), {'result': 'reject', 'reason': 'Blurry photos'});
    expect(find.text(en.market('rejected')), findsOneWidget);

    await tapKey(tester, 'review-l1-approve');
    expect(bodyOf(server, 'POST /v1/admin/reviews/l1'), {'result': 'approve'});
    expect(find.text(en.market('approved')), findsOneWidget);
  });

  testWidgets('someone else reviewed it first: the list is read again', (tester) async {
    final server = await openApp(tester, reviewer: true);
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/admin/reviews', 200, [listingJson('l1', 'Linen shirt', step: 'auto_checked')]);
    server.json('POST /v1/admin/reviews/l1', 409, {'detail': 'the listing is not waiting for review: content_reviewed'});
    await tapKey(tester, 'market');
    await tapKey(tester, 'market-review');
    await tapKey(tester, 'review-l1-approve');
    expect(find.text(en.market('alreadyReviewed')), findsOneWidget);
    expect(server.routes.where((r) => r == 'GET /v1/admin/reviews').length, 2);
  });
}
