import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/app.dart';
import 'package:dolab_mobile/auth/session.dart';
import 'package:dolab_mobile/auth/token_store.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/market/countries.dart';
import 'package:dolab_mobile/market/market.dart';
import 'package:dolab_mobile/strings.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

Map<String, Object?> listingJson(String id, String title,
        {String kind = 'used', String type = 'shirt', String? step, String? reason, bool mine = false, String? itemId,
        bool? reserved, String? sellerRating, int? sellerRatings, bool? reported}) =>
    {
      'id': id, 'title': title, 'description': null, 'price': '25.00', 'currency': 'SSP', 'size': 'M',
      'kind': kind, 'type': type, 'colour': 'white', 'photos': <Object?>[], 'published_at': null, 'mine': mine,
      'item_id': itemId, 'review_status': step, 'reject_reason': reason, 'created_at': '2026-12-15T09:00:00Z',
      if (reserved != null) 'reserved': reserved, if (sellerRating != null) 'seller_rating': sellerRating, if (sellerRatings != null) 'seller_ratings': sellerRatings, if (reported != null) 'reported': reported,
    };

Map<String, Object?> orderJson(String id,
        {String status = 'requested', String role = 'buyer', String? cancelledBy, Map<String, Object?>? rating}) =>
    {
      'id': id, 'listing_id': 'l1', 'title': 'Linen shirt', 'price': '25.00', 'currency': 'SSP', 'note': null,
      'status': status, 'role': role, 'cancelled_by': cancelledBy, 'rating': rating,
      'created_at': '2026-12-15T09:00:00Z', 'updated_at': '2026-12-15T09:00:00Z',
    };

Map<String, Object?> conversationJson(String id, {int unread = 0, bool open = true, List<Object?>? messages}) => {
      'id': id, 'listing_id': 'l1', 'title': 'Linen shirt', 'role': 'buyer', 'open': open, 'unread': unread,
      'message_count': messages?.length ?? 1, 'created_at': '2026-12-15T09:00:00Z',
      'last_message_at': '2026-12-15T09:30:00Z', if (messages != null) 'messages': messages,
    };

Map<String, Object?> messageJson(int n, String body, {bool mine = false}) =>
    {'n': n, 'body': body, 'mine': mine, 'created_at': '2026-12-15T09:30:00Z'};

/// The app signed in, with the market open or closed for this account.
Future<FakeServer> openApp(WidgetTester tester,
    {bool open = true,
    bool reviewer = false,
    String? country = 'SS',
    List<Object?> items = const [],
    Locale locale = const Locale('en')}) async {
  // A tall phone, so every part of a screen is built and in view.
  tester.view.physicalSize = const Size(1080, 4400);
  tester.view.devicePixelRatio = 2.5;
  addTearDown(tester.view.reset);
  final server = FakeServer()
    ..json('POST /v1/auth/refresh', 200, tokens('a', 'r2'))
    ..json('GET /v1/sync', 200, page([for (final (i, item) in items.indexed) change(i + 1, 'item', item)], 'c1'))
    ..json('GET /v1/market', 200, {'open': open, 'reviewer': reviewer, 'country': country});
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

    test('a listing the automatic check could not vouch for is marked for the reviewer (phase 4g)', () {
      ListingOut listing(bool? flagged, String? typed) => ListingOut.fromJson({
            'id': 'l-1', 'title': 'Clock', 'description': null, 'price': '20', 'currency': 'SSP', 'size': null,
            'kind': 'used', 'type': otherType, 'colour': null, 'photos': <Object>[], 'published_at': null,
            'mine': false, if (flagged != null) 'auto_flagged': flagged, if (typed != null) 'typed_type': typed,
          });
      expect(reviewFlag(listing(true, 'ديكور'), ar), ar.market('reviewFlag').replaceAll('{type}', 'ديكور'));
      expect(reviewFlag(listing(true, null), en), en.market('reviewFlagNoType'));
      expect(reviewFlag(listing(false, null), en), isNull);
      expect(reviewFlag(listing(null, null), en), isNull);
      expect(typeLabel(otherType, ar), 'أخرى');
      expect(typeLabel(otherType, en), 'Other');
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

  group('countries (phase 4e)', () {
    test('names in both languages, sorted by the name, with a guess and a currency', () {
      expect(countryName('SS', arabic: false), 'South Sudan');
      expect(countryName('SS', arabic: true), 'جنوب السودان');
      expect(isCountry('SS'), isTrue);
      expect(isCountry('ss'), isFalse);
      final english = countryChoices(arabic: false);
      expect(english.length, greaterThan(240));
      expect(english.indexOf('SD'), lessThan(english.indexOf('SE'))); // Sudan before Sweden
      expect(guessCountry('Africa/Juba', 'US'), 'SS');
      expect(guessCountry('UTC', 'sd'), 'SD');
      expect(guessCountry(null, 'XX'), isNull);
      expect(currencyOf('SS'), 'SSP');
      expect(currencyOf('FR'), 'EUR');
      expect(currencyOf('AQ'), '');
    });

    test('the country refusals are worded', () {
      expect(marketErrorText(ApiError(409, code: 'country_needed'), en), en.market('countryFirst'));
      expect(marketErrorText(ApiError(409, code: 'other_country'), ar), ar.market('otherCountry'));
    });
  });

  testWidgets('without a country the market asks for it first, then searches', (tester) async {
    // The phone's region fills the choice in ahead.
    tester.platformDispatcher.localeTestValue = const Locale('en', 'SD');
    addTearDown(tester.platformDispatcher.clearLocaleTestValue);
    final server = await openApp(tester, country: null);
    server.json('PATCH /v1/me', 200, {'country': 'SD'});
    server.json('GET /v1/listings', 200, [listingJson('l1', 'Linen shirt')]);
    await tapKey(tester, 'market');
    expect(find.byKey(const Key('country-chooser')), findsOneWidget);
    expect(server.routes, isNot(contains('GET /v1/listings')));

    expect(find.text('Sudan'), findsOneWidget);
    await tapKey(tester, 'country-save');
    expect(bodyOf(server, 'PATCH /v1/me'), {'country': 'SD'});
    expect(find.byKey(const Key('country-chooser')), findsNothing);
    expect(find.text('Linen shirt'), findsOneWidget);
  });

  testWidgets('a refused search for want of a country shows the chooser', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 409, {'detail': {'code': 'country_needed', 'message': 'choose your country'}});
    await tapKey(tester, 'market');
    expect(find.byKey(const Key('country-chooser')), findsOneWidget);
    expect(find.byKey(const Key('market-error')), findsNothing);
  });

  testWidgets('selling without a country asks for it, then fills the currency in', (tester) async {
    tester.platformDispatcher.localeTestValue = const Locale('en'); // no region: no guess
    addTearDown(tester.platformDispatcher.clearLocaleTestValue);
    final server = await openApp(tester, country: null, items: [itemJson('a', 'White shirt')]);
    server.json('PATCH /v1/me', 200, {'country': 'SS'});
    await tester.tap(find.text('White shirt'));
    await tester.pumpAndSettle();
    await tapKey(tester, 'sell');
    expect(find.byKey(const Key('country-chooser')), findsOneWidget);
    expect(find.byKey(const Key('sell-send')), findsNothing);

    // Saving without a choice says what is missing.
    await tapKey(tester, 'country-save');
    expect(find.text(en.market('countryPick')), findsOneWidget);
    expect(server.routes, isNot(contains('PATCH /v1/me')));
    // Chosen as a person would, from the list: South Sudan is near the end of the open menu.
    await tapKey(tester, 'country');
    await tester.scrollUntilVisible(find.byKey(const Key('country-SS')), 400,
        scrollable: find.byType(Scrollable).last);
    await tester.tap(find.byKey(const Key('country-SS')).last);
    await tester.pumpAndSettle();
    await tapKey(tester, 'country-save');
    expect(bodyOf(server, 'PATCH /v1/me'), {'country': 'SS'});
    expect(find.byKey(const Key('sell-send')), findsOneWidget);
    expect(tester.widget<TextField>(find.byKey(const Key('sell-currency'))).controller!.text, 'SSP');
  });

  testWidgets('a listing in another country cannot be ordered, and says why', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 200, [listingJson('l1', 'Linen shirt')]);
    server.json('GET /v1/listings/l1', 200, listingJson('l1', 'Linen shirt'));
    server.json('POST /v1/orders', 409, {'detail': {'code': 'other_country', 'message': 'another country'}});
    await tapKey(tester, 'market');
    await tester.tap(find.text('Linen shirt'));
    await tester.pumpAndSettle();
    await tapKey(tester, 'buyer-buy');
    expect(find.text(en.market('otherCountry')), findsOneWidget);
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
    expect(find.text(en.market('noRatings')), findsOneWidget);
    expect(find.byKey(const Key('buyer-buy')), findsOneWidget);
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
    // South Sudan's currency is filled in ahead (phase 4e).
    expect(tester.widget<TextField>(find.byKey(const Key('sell-currency'))).controller!.text, 'SSP');

    await tester.enterText(find.byKey(const Key('sell-currency')), '');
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

  testWidgets('an item whose type is not on the quick list goes to a person, and the seller is told (phase 4g)',
      (tester) async {
    final server = await openApp(tester, items: [itemJson('a', 'Odd thing', category: 'gadget')], locale: const Locale('ar'));
    final flagged = {
      ...listingJson('l1', 'Odd thing', type: otherType, step: 'auto_checked', mine: true, itemId: 'a'),
      'auto_flagged': true, 'typed_type': 'gadget',
    };
    server.json('POST /v1/listings', 201, flagged);
    server.json('GET /v1/listings/l1', 200, flagged);
    await tester.tap(find.text('Odd thing'));
    await tester.pumpAndSettle();
    await tapKey(tester, 'sell');
    await tester.enterText(find.byKey(const Key('sell-price')), '10');
    await tester.enterText(find.byKey(const Key('sell-currency')), 'USD');
    await tapKey(tester, 'sell-send');
    expect(find.text(ar.market('sent')), findsOneWidget);
    expect(find.text(ar.marketStep('auto_checked')), findsOneWidget);
    expect(find.text(ar.market('flaggedForSeller')), findsOneWidget);
    expect(find.text(ar.market('otherType')), findsOneWidget);
    expect(find.byKey(const Key('sell-send')), findsNothing);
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
    server.json('GET /v1/admin/reviews', 200, [
      listingJson('l1', 'Linen shirt', step: 'auto_checked'),
      {...listingJson('l2', 'Wall clock', type: otherType, step: 'auto_checked'), 'auto_flagged': true, 'typed_type': 'Decor'},
    ]);
    server.json('POST /v1/admin/reviews/l1', 200, listingJson('l1', 'Linen shirt', step: 'rejected'));
    await tapKey(tester, 'market');
    await tapKey(tester, 'market-review');
    expect(find.byKey(const Key('review-l1')), findsOneWidget);
    // Only the listing the automatic check could not vouch for is marked, with its typed type.
    expect(find.byKey(const Key('review-l1-flag')), findsNothing);
    final list = find.descendant(of: find.byKey(const Key('review-list')), matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(find.byKey(const Key('review-l2-flag')), 300, scrollable: list);
    expect(find.text(en.market('reviewFlag').replaceAll('{type}', 'Decor')), findsOneWidget);
    await tester.scrollUntilVisible(find.byKey(const Key('review-l1-reject')), -300, scrollable: list);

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

  group('orders, ratings and messages (phase 4d)', () {
    test('each side sees only the actions open to it', () {
      OrderOut o(String status, String role) => OrderOut.fromJson(orderJson('o1', status: status, role: role));
      expect(orderActions(o('requested', 'seller')), ['accept', 'decline']);
      expect(orderActions(o('requested', 'buyer')), ['cancel']);
      expect(orderActions(o('accepted', 'seller')), ['complete', 'cancel']);
      expect(orderActions(o('accepted', 'buyer')), ['cancel']);
      expect(orderActions(o('completed', 'seller')), isEmpty);
      expect(canRate(o('completed', 'buyer')), isTrue);
      expect(canRate(o('completed', 'seller')), isFalse);
      expect(canRate(o('accepted', 'buyer')), isFalse);
    });

    test('a cancelled order says who cancelled it', () {
      OrderOut o(String role, String by) =>
          OrderOut.fromJson(orderJson('o1', status: 'cancelled', role: role, cancelledBy: by));
      expect(orderStateText(o('buyer', 'buyer'), en), en.market('cancelledByYou'));
      expect(orderStateText(o('buyer', 'seller'), en), en.market('cancelledByOther.buyer'));
      expect(orderStateText(o('seller', 'market'), en), en.market('cancelledByMarket'));
    });

    test("the seller's rating shows in Western digits, and only once rated", () {
      ListingOut l({String? avg, int? count}) =>
          ListingOut.fromJson(listingJson('l1', 'Shirt', sellerRating: avg, sellerRatings: count));
      expect(ratingText(l(), en), isNull);
      expect(ratingText(l(avg: '4.50', count: 2), en), en.marketSellerRating('4.5', 2));
      expect(ratingText(l(avg: '5.00', count: 1), ar), ar.marketSellerRating('5', 1));
    });

    test('a message is needed, and not too long', () {
      expect(messageError('   ', en), en.market('messageRequired'));
      expect(messageError('x' * 1001, en), en.tooLongMax(1000));
      expect(messageError(' Is it still for sale? ', en), isNull);
    });

    test('every new market word is in both languages', () {
      for (final key in ['messages', 'orders', 'reports', 'buy', 'report', 'noRatings', 'reservedNow', 'tooMany']) {
        expect(ar.market(key), isNot('market.$key'));
        expect(en.market(key), isNot('market.$key'));
      }
      for (final r in reportReasons) {
        expect(ar.market('reasonOption.$r'), isNot('market.reasonOption.$r'));
      }
      for (final a in ['accept', 'decline', 'cancel', 'complete']) {
        expect(en.market('action.$a'), isNot('market.action.$a'));
        expect(ar.market('actionDone.$a'), isNot('market.actionDone.$a'));
      }
    });
  });

  testWidgets("a buyer writes to the seller, asks to buy, and reports someone else's listing", (tester) async {
    final server = await openApp(tester);
    final listing = listingJson('l1', 'Linen shirt', step: null, sellerRating: '4.50', sellerRatings: 2);
    server.json('GET /v1/listings', 200, [listing]);
    server.json('GET /v1/listings/l1', 200, listing);
    server.json('POST /v1/conversations', 201, conversationJson('c1'));
    server.json('POST /v1/orders', 201, orderJson('o1'));
    server.json('POST /v1/listings/l1/report', 201,
        {'id': 'r1', 'listing_id': 'l1', 'reason': 'fraud', 'details': null, 'status': 'open', 'created_at': '2026-12-15T09:00:00Z'});
    await tapKey(tester, 'market');
    await tester.tap(find.text('Linen shirt'));
    await tester.pumpAndSettle();
    expect(find.text(en.marketSellerRating('4.5', 2)), findsOneWidget);

    await tapKey(tester, 'buyer-send');
    expect(find.text(en.market('messageRequired')), findsOneWidget);
    expect(server.routes, isNot(contains('POST /v1/conversations')));
    await tester.enterText(find.byKey(const Key('buyer-message')), ' Is it still for sale? ');
    await tapKey(tester, 'buyer-send');
    expect(bodyOf(server, 'POST /v1/conversations'), {'listing_id': 'l1', 'body': 'Is it still for sale?'});
    expect(find.text(en.market('messageSent')), findsOneWidget);
    expect(find.byKey(const Key('buyer-open-conversation')), findsOneWidget);

    await tester.enterText(find.byKey(const Key('buyer-note')), ' Saturday morning ');
    await tapKey(tester, 'buyer-buy');
    expect(bodyOf(server, 'POST /v1/orders'), {'listing_id': 'l1', 'note': 'Saturday morning'});
    expect(find.text(en.market('ordered')), findsOneWidget);
    expect(find.byKey(const Key('buyer-buy')), findsNothing);
    expect(find.byKey(const Key('buyer-orders')), findsOneWidget);

    await tapKey(tester, 'buyer-report');
    await tapKey(tester, 'buyer-report-send');
    expect(find.text(en.market('reasonNeeded')), findsOneWidget);
    await tapKey(tester, 'buyer-reason-fraud');
    await tapKey(tester, 'buyer-report-send');
    expect(bodyOf(server, 'POST /v1/listings/l1/report'), {'reason': 'fraud'});
    expect(find.text(en.market('reported')), findsOneWidget);
    expect(find.byKey(const Key('buyer-report-send')), findsNothing);
  });

  testWidgets('a reserved listing cannot be ordered, and one already reported says so', (tester) async {
    final server = await openApp(tester);
    final listing = listingJson('l1', 'Linen shirt', reserved: true, reported: true);
    server.json('GET /v1/listings', 200, [listing]);
    server.json('GET /v1/listings/l1', 200, listing);
    await tapKey(tester, 'market');
    await tester.tap(find.text('Linen shirt'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('buyer-reserved')), findsOneWidget);
    expect(find.byKey(const Key('buyer-buy')), findsNothing);
    await tapKey(tester, 'buyer-report');
    expect(find.byKey(const Key('buyer-reported')), findsOneWidget);
  });

  testWidgets('the market links to messages with the unread count; a conversation is read and answered', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/conversations/unread', 200, {'unread': 2});
    server.json('GET /v1/conversations', 200, [conversationJson('c1', unread: 2)]);
    server.json('GET /v1/conversations/c1', 200,
        conversationJson('c1', unread: 2, messages: [messageJson(1, 'Is it still for sale?', mine: true), messageJson(2, 'Yes it is')]));
    server.json('GET /v1/conversations/c1', 200, conversationJson('c1', messages: [messageJson(3, 'See you Saturday', mine: true)]));
    server.json('POST /v1/conversations/c1/read', 204, null);
    server.json('POST /v1/conversations/c1/messages', 201, messageJson(3, 'See you Saturday', mine: true));
    await tapKey(tester, 'market');
    expect(find.text(en.marketMessagesCount(2)), findsOneWidget);

    await tapKey(tester, 'market-messages');
    expect(find.byKey(const Key('conversation-c1-unread')), findsOneWidget);
    await tapKey(tester, 'conversation-c1');
    expect(find.text('Yes it is'), findsOneWidget);
    expect(bodyOf(server, 'POST /v1/conversations/c1/read'), {'up_to': 2});

    await tester.enterText(find.byKey(const Key('conversation-body')), ' See you Saturday ');
    await tapKey(tester, 'conversation-send');
    expect(bodyOf(server, 'POST /v1/conversations/c1/messages'), {'body': 'See you Saturday'});
    expect(server.sent.last.url.queryParameters, {'after': '2'});
    expect(find.byKey(const Key('message-3')), findsOneWidget);
    expect(find.byKey(const Key('message-1')), findsOneWidget);
  });

  testWidgets('a seller accepts an order, then completes it after asking', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/orders', 200, <Object?>[]);
    server.json('GET /v1/orders', 200, [orderJson('o1', role: 'seller')]);
    server.json('GET /v1/orders', 200, [orderJson('o1', role: 'seller', status: 'accepted')]);
    server.json('GET /v1/orders', 200, [orderJson('o1', role: 'seller', status: 'completed')]);
    server.json('POST /v1/orders/o1/accept', 200, orderJson('o1', role: 'seller', status: 'accepted'));
    server.json('POST /v1/orders/o1/complete', 200, orderJson('o1', role: 'seller', status: 'completed'));
    await tapKey(tester, 'market');
    await tapKey(tester, 'market-orders');
    expect(find.byKey(const Key('orders-none')), findsOneWidget);
    await tapKey(tester, 'orders-seller');
    expect(server.sent.lastWhere((r) => r.url.path == '/v1/orders').url.queryParameters['role'], 'seller');
    expect(find.text(en.market('orderState.requested')), findsOneWidget);

    await tapKey(tester, 'order-o1-accept');
    expect(server.routes, contains('POST /v1/orders/o1/accept'));
    expect(find.text(en.market('actionDone.accept')), findsOneWidget);
    expect(find.byKey(const Key('order-o1-complete')), findsOneWidget);

    await tapKey(tester, 'order-o1-complete');
    expect(server.routes, isNot(contains('POST /v1/orders/o1/complete')));
    await tapKey(tester, 'complete-sure');
    expect(server.routes, contains('POST /v1/orders/o1/complete'));
    expect(find.text(en.market('orderState.completed')), findsOneWidget);
    expect(find.byKey(const Key('order-o1-cancel')), findsNothing);
  });

  testWidgets('a buyer rates a completed order, with stars needed', (tester) async {
    final server = await openApp(tester);
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/orders', 200, [orderJson('o1', status: 'completed')]);
    server.json('PUT /v1/orders/o1/rating', 200, orderJson('o1', status: 'completed', rating: {
      'stars': 4, 'comment': 'Quick and friendly', 'created_at': '2026-12-15T10:00:00Z', 'updated_at': '2026-12-15T10:00:00Z',
    }));
    await tapKey(tester, 'market');
    await tapKey(tester, 'market-orders');
    await tapKey(tester, 'order-o1-rate');
    expect(find.text(en.market('starsNeeded')), findsOneWidget);
    expect(server.routes, isNot(contains('PUT /v1/orders/o1/rating')));

    await tapKey(tester, 'order-o1-stars-4');
    await tester.enterText(find.byKey(const Key('order-o1-comment')), ' Quick and friendly ');
    await tapKey(tester, 'order-o1-rate');
    expect(bodyOf(server, 'PUT /v1/orders/o1/rating'), {'stars': 4, 'comment': 'Quick and friendly'});
    expect(find.text(en.market('ratingSaved')), findsOneWidget);
    expect(find.text(en.marketYourRating(4)), findsOneWidget);
  });

  testWidgets('a reviewer removes a reported listing only with a reason, and keeps another', (tester) async {
    final server = await openApp(tester, reviewer: true);
    Map<String, Object?> report(String id, String reason) => {
          'id': id, 'listing_id': 'l$id', 'reason': reason, 'details': id == '1' ? 'Not what the photo shows' : null,
          'status': 'open', 'created_at': '2026-12-15T09:00:00Z', 'listing': listingJson('l$id', 'Shirt $id', step: 'published'),
        };
    server.json('GET /v1/listings', 200, <Object?>[]);
    server.json('GET /v1/admin/reports', 200, [report('1', 'fraud'), report('2', 'duplicate')]);
    server.json('GET /v1/admin/reports', 200, [report('2', 'duplicate')]);
    server.json('GET /v1/admin/reports', 200, <Object?>[]);
    server.json('POST /v1/admin/reports/1', 200, {'id': '1'});
    server.json('POST /v1/admin/reports/2', 200, {'id': '2'});
    await tapKey(tester, 'market');
    await tapKey(tester, 'market-reports');
    expect(find.text('Not what the photo shows'), findsOneWidget);
    expect(find.text(en.marketReportOf(en.market('reasonOption.fraud'))), findsOneWidget);

    await tapKey(tester, 'report-1-remove');
    expect(find.text(en.market('removeReasonNeeded')), findsOneWidget);
    expect(server.routes, isNot(contains('POST /v1/admin/reports/1')));
    await tester.enterText(find.byKey(const Key('report-1-reason')), ' Fake listing ');
    await tapKey(tester, 'report-1-remove');
    expect(bodyOf(server, 'POST /v1/admin/reports/1'), {'result': 'remove', 'reason': 'Fake listing'});
    expect(find.text(en.market('removed')), findsOneWidget);
    expect(find.byKey(const Key('report-1')), findsNothing);

    await tapKey(tester, 'report-2-dismiss');
    expect(bodyOf(server, 'POST /v1/admin/reports/2'), {'result': 'dismiss'});
    expect(find.byKey(const Key('reports-none')), findsOneWidget);
  });
}
