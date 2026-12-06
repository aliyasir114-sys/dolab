// What the API answers decodes into the generated models and back (step E2, notice #108).
import 'package:dolab_api/dolab_api.dart';
import 'package:test/test.dart';

const item = <String, dynamic>{
  'added_at': '2026-12-05T10:00:00Z',
  'category': 'shirt',
  'color_confidence': null,
  'color_confirmed': false,
  'cost_per_wear': null,
  'cover_thumb_url': null,
  'currency': null,
  'id': '8e7239bb-06fd-4e3a-b40c-2b4f8e0c1a11',
  'last_worn_at': '2026-12-05',
  'name': 'Classic white shirt',
  'primary_color': 'white',
  'purchase_date': null,
  'purchase_price': '45.50',
  'secondary_colors': <String>['grey'],
  'status': 'available',
  'updated_at': '2026-12-05T10:00:00.123456Z',
  'version': '0.2',
  'wear_count': 1,
};

void main() {
  test('a sync page with every kind of change', () {
    final page = SyncPage.fromJson(<String, dynamic>{
      'changes': [
        {'seq': 0, 'type': 'settings', 'settings': {'locale': 'ar', 'timezone': 'Africa/Juba', 'version': '0.1'}},
        {'seq': 1, 'type': 'item', 'item': item},
        {
          'seq': 2, 'type': 'photo',
          'photo': {
            'id': 'p1', 'item_id': item['id'], 'content_type': 'image/jpeg', 'width': 600, 'height': 800,
            'size_bytes': 12345, 'created_at': '2026-12-05T10:01:00Z',
          },
        },
        {'seq': 3, 'type': 'wear', 'wear': {'id': 'w1', 'item_id': item['id'], 'worn_on': '2026-12-05'}},
        {'seq': 4, 'type': 'deleted', 'deleted': {'entity_type': 'photo', 'entity_id': 'p1'}},
      ],
      'next_cursor': 'djE6MC40',
      'has_more': false,
    });
    expect(page.changes.map((c) => c.type), ['settings', 'item', 'photo', 'wear', 'deleted']);
    expect(page.changes[0].settings!.timezone, 'Africa/Juba');
    final shirt = page.changes[1].item!;
    expect(shirt.version, '0.2');
    expect(shirt.wearCount, 1);
    expect(shirt.secondaryColors, ['grey']);
    expect(shirt.updatedAt.toUtc().microsecond, 456);
    expect(page.changes[2].photo!.width, 600);
    expect(page.changes[4].deleted!.entityType, 'photo');
    expect(page.hasMore, isFalse);
  });

  test('an item goes back to the JSON it came from', () {
    final again = ItemOut.fromJson(item).toJson();
    expect(again['id'], item['id']);
    expect(again['secondary_colors'], ['grey']);
    expect(again['purchase_price'], '45.50');
    expect(again.containsKey('cover_thumb_url'), isFalse); // unset optional fields are left out
    expect(DateTime.parse(again['added_at'] as String), DateTime.parse(item['added_at'] as String));
  });
}
