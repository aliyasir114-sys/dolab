import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/local/sqlite_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'fake_server.dart';

Future<SqliteWardrobeStore> openStore() =>
    SqliteWardrobeStore.open(databaseFactoryFfi, inMemoryDatabasePath);

SyncPage pageOf(List<Object?> changes, String next) =>
    SyncPage.fromJson(page(changes, next));

void main() {
  sqfliteFfiInit();

  test('a page is applied with its cursor', () async {
    final store = await openStore();
    await store.apply(pageOf([
      change(0, 'settings', {'locale': 'ar', 'timezone': 'Africa/Juba', 'version': '0.1'}),
      change(1, 'item', itemJson('a', 'Shirt')),
      change(2, 'photo', {'id': 'p', 'item_id': 'a', 'content_type': 'image/jpeg', 'width': 1, 'height': 1,
        'size_bytes': 1, 'created_at': '2026-12-01T10:01:00Z'}),
      change(3, 'wear', {'id': 'w', 'item_id': 'a', 'worn_on': '2026-12-02'}),
    ], 'c3'));
    expect(await store.cursor(), 'c3');
    expect((await store.items()).single.name, 'Shirt');
    expect((await store.photosOf('a')).single.id, 'p');
    expect((await store.settings())!.timezone, 'Africa/Juba');
    await store.close();
  });

  test('the same page twice changes nothing more; a later state replaces the earlier', () async {
    final store = await openStore();
    final first = pageOf([change(1, 'item', itemJson('a', 'Shirt'))], 'c1');
    await store.apply(first);
    await store.apply(first);
    await store.apply(pageOf([change(2, 'item', itemJson('a', 'Linen shirt', version: 2))], 'c2'));
    final items = await store.items();
    expect(items.map((i) => (i.name, i.version)), [('Linen shirt', '0.2')]);
    await store.close();
  });

  test('a deleted item takes its photos and wear logs with it; a deleted photo goes alone', () async {
    final store = await openStore();
    final photo = {'item_id': 'a', 'content_type': 'image/jpeg', 'width': 1, 'height': 1, 'size_bytes': 1,
      'created_at': '2026-12-01T10:01:00Z'};
    await store.apply(pageOf([
      change(1, 'item', itemJson('a', 'Shirt')),
      change(2, 'item', itemJson('b', 'Shoes')),
      change(3, 'photo', {...photo, 'id': 'p1'}),
      change(4, 'photo', {...photo, 'id': 'p2', 'item_id': 'b'}),
      change(5, 'wear', {'id': 'w', 'item_id': 'a', 'worn_on': '2026-12-02'}),
    ], 'c5'));
    await store.apply(pageOf([
      change(6, 'deleted', {'entity_type': 'item', 'entity_id': 'a'}),
      change(7, 'deleted', {'entity_type': 'photo', 'entity_id': 'p2'}),
    ], 'c7'));
    expect((await store.items()).map((i) => i.id), ['b']);
    expect(await store.photosOf('a'), isEmpty);
    expect(await store.photosOf('b'), isEmpty);
    await store.close();
  });

  test('a page that fails half way leaves nothing of it, cursor included', () async {
    final store = await openStore();
    await store.apply(pageOf([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'));
    final broken = SyncPage(
      changes: [
        SyncChange.fromJson(change(2, 'item', itemJson('b', 'Shoes'))),
        const SyncChange(seq: 3, type: 'something-new'),
      ],
      nextCursor: 'c3',
      hasMore: false,
    );
    await expectLater(store.apply(broken), throwsStateError);
    expect(await store.cursor(), 'c1');
    expect((await store.items()).map((i) => i.id), ['a']);
    await store.close();
  });

  test('filters by status and searches name and type in any case, Arabic included', () async {
    final store = await openStore();
    await store.apply(pageOf([
      change(1, 'item', itemJson('a', 'White Shirt', added: '2026-12-01T10:00:00Z')),
      change(2, 'item', itemJson('b', 'جلابية بيضاء', category: 'jalabiya', status: 'laundry', added: '2026-12-02T10:00:00Z')),
      change(3, 'item', itemJson('c', 'Shoes', category: 'shoes', added: '2026-12-03T10:00:00Z')),
    ], 'c3'));
    expect((await store.items(status: 'laundry')).map((i) => i.id), ['b']);
    expect((await store.items(query: 'SHIRT')).map((i) => i.id), ['a']);
    expect((await store.items(query: 'جلابية')).map((i) => i.id), ['b']);
    expect((await store.items(query: 'shoes')).map((i) => i.id), ['c']);
    expect((await store.items(query: '%')), isEmpty);
    expect((await store.items()).map((i) => i.id), ['a', 'b', 'c']);
    await store.close();
  });

  test('clear forgets everything, the cursor too', () async {
    final store = await openStore();
    await store.apply(pageOf([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'));
    await store.clear();
    expect(await store.cursor(), isNull);
    expect(await store.items(), isEmpty);
    await store.close();
  });

  test('P6: no table or column holds the profile (decision 16)', () async {
    final store = await openStore();
    final names = (await store.tablesAndColumns()).join(' ').toLowerCase();
    for (final word in ['profile', 'height', 'weight', 'size', 'body', 'face']) {
      expect(names.contains(word), isFalse, reason: word);
    }
    await store.close();
  });
}
