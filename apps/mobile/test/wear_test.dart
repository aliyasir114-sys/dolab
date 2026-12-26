import 'package:dolab_mobile/items/garment_view.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';
import 'item_actions_test.dart' show Wardrobe, open, openItem;

/// "I'll wear it today" from the wardrobe and from the item, and its undo. testNow is 2026-12-15.
const day = '2026-12-15';

void serve(FakeServer server, Wardrobe wardrobe, {int counted = 1}) {
  server
    ..on('POST /v1/items/item-1/wear', (_) {
      wardrobe.items['item-1'] = {...itemJson('item-1', 'White shirt'), 'wear_count': counted, 'last_worn_at': day};
      return jsonResponse(wardrobe.items['item-1']);
    })
    ..on('DELETE /v1/items/item-1/wear/$day', (_) {
      wardrobe.items['item-1'] = itemJson('item-1', 'White shirt');
      return jsonResponse(wardrobe.items['item-1']);
    });
}

final wear = find.byKey(const Key('wear-item-1'));

void main() {
  testWidgets('worn from the wardrobe, then taken back', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    serve(server, wardrobe);
    await tester.tap(wear);
    await tester.pumpAndSettle();
    expect(find.text("White shirt: Today's wear is recorded."), findsOneWidget);
    final message = tester.element(find.text("White shirt: Today's wear is recorded."));
    expect(DefaultTextStyle.of(message).style.fontFamily, 'SpaceGrotesk'); // Android's own font has no part in DOLAB
    expect(find.descendant(of: wear, matching: find.text('I wore it today')), findsOneWidget);
    expect(tester.widget<TextButton>(wear).onPressed, isNull);

    await tester.tap(find.text('Undo'));
    await tester.pumpAndSettle();
    expect(find.text('White shirt: The wear was taken back.'), findsOneWidget);
    expect(find.descendant(of: wear, matching: find.text("I'll wear it today")), findsOneWidget);
    expect(tester.widget<TextButton>(wear).onPressed, isNotNull);
    expect(server.routes, contains('DELETE /v1/items/item-1/wear/$day'));
  });

  testWidgets('the message goes by itself', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    serve(server, wardrobe);
    await tester.tap(wear);
    await tester.pumpAndSettle();
    await tester.pump(const Duration(seconds: 9));
    await tester.pumpAndSettle();
    expect(find.text('Undo'), findsNothing);
  });

  testWidgets('a day recorded before, on another device, is not offered for undo', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    serve(server, wardrobe, counted: 0); // the count did not rise
    await tester.tap(wear);
    await tester.pumpAndSettle();
    expect(find.text("White shirt: Today's wear is recorded."), findsOneWidget);
    expect(find.text('Undo'), findsNothing);
  });

  testWidgets('without a connection it says so and the item stays as it was', (tester) async {
    final (server, _, _) = await open(tester);
    server.on('POST /v1/items/item-1/wear', (_) => throw http.ClientException('no network'));
    await tester.tap(wear);
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('wear-message')), findsOneWidget);
    expect(find.text('Undo'), findsNothing);
    expect(tester.widget<TextButton>(wear).onPressed, isNotNull);
  });

  testWidgets('an item in the laundry has no wear button', (tester) async {
    await open(tester, status: 'laundry');
    expect(wear, findsNothing);
  });

  testWidgets("taken back from the item's page, and after leaving it", (tester) async {
    final (server, wardrobe, _) = await open(tester);
    serve(server, wardrobe);
    await openItem(tester);
    await tester.tap(find.byKey(const Key('wear')));
    await tester.pumpAndSettle();
    expect(find.text(day), findsOneWidget);
    await tester.tap(find.text('Undo'));
    await tester.pumpAndSettle();
    expect(find.text('Not worn yet'), findsOneWidget);

    await tester.tap(find.byKey(const Key('wear')));
    await tester.pumpAndSettle();
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Undo'));
    await tester.pumpAndSettle();
    expect(find.descendant(of: wear, matching: find.text("I'll wear it today")), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('type and colour narrow the wardrobe, and clear together', (tester) async {
    final (_, wardrobe, _) = await open(tester);
    wardrobe.items['b'] = {...itemJson('b', 'Navy jalabiya', category: 'جلابية'), 'primary_color': 'كحلي'};
    await tester.drag(find.byKey(const Key('summary')), const Offset(0, 400));
    await tester.pumpAndSettle();
    expect(find.byType(GarmentView), findsNWidgets(2));

    await tester.tap(find.byKey(const Key('choose-type-any')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Jalabiya').last);
    await tester.pumpAndSettle();
    expect(find.text('Navy jalabiya'), findsOneWidget);
    expect(find.text('White shirt'), findsNothing);

    await tester.tap(find.byKey(const Key('choose-colour-any')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('white').last);
    await tester.pumpAndSettle();
    expect(find.text('No items match your search.'), findsOneWidget);

    await tester.tap(find.byKey(const Key('clear-search')));
    await tester.pumpAndSettle();
    expect(find.byType(GarmentView), findsNWidgets(2));
    expect(find.byKey(const Key('choose-type-any')), findsOneWidget);
  });

  testWidgets('an item with a photo asks for its link; a wardrobe without photos does not', (tester) async {
    final (server, wardrobe, _) = await open(tester);
    expect(server.routes, isNot(contains('GET /v1/items')));
    server
      ..on('GET /v1/items', (_) => jsonResponse([
            {...wardrobe.items['item-1']!, 'cover_thumb_url': '/v1/media/p?sig=1'},
          ]))
      ..on('GET /v1/sync', (_) => jsonResponse(page([
            change(9, 'photo', {'id': 'p', 'item_id': 'item-1', 'content_type': 'image/jpeg', 'width': 1, 'height': 1,
              'size_bytes': 1, 'created_at': '2026-12-01T10:01:00Z'}),
          ], 'c9')));
    // The first answer in the queue is the one from open(); the second brings the photo.
    for (var i = 0; i < 2; i++) {
      await tester.drag(find.byKey(const Key('summary')), const Offset(0, 400));
      await tester.pumpAndSettle();
    }
    expect(tester.widget<GarmentView>(find.byType(GarmentView)).photoUrl, 'https://api.test/v1/media/p?sig=1');
  });
}
