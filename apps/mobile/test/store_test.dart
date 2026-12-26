import 'dart:io';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/local/pending.dart';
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

  test('a wear taken back goes with the item that came again; earlier wears stay', () async {
    final folder = Directory.systemTemp.createTempSync('dolab-store-');
    addTearDown(() => folder.deleteSync(recursive: true));
    final path = '${folder.path}/wardrobe.db';
    Future<void> apply(SyncPage page) async {
      final store = await SqliteWardrobeStore.open(databaseFactoryFfi, path);
      await store.apply(page);
      await store.close();
    }

    Future<List<Object?>> wears() async {
      final db = await databaseFactoryFfi.openDatabase(path);
      final rows = await db.query('wears', orderBy: 'id');
      await db.close();
      return [for (final row in rows) row['id']];
    }

    await apply(pageOf([
      change(1, 'wear', {'id': 'w1', 'item_id': 'a', 'worn_on': '2026-12-02'}),
      change(2, 'wear', {'id': 'w2', 'item_id': 'a', 'worn_on': '2026-12-05'}),
      change(3, 'item', itemJson('a', 'Shirt', worn: '2026-12-05')),
    ], 'c3'));
    expect(await wears(), ['w1', 'w2']);
    await apply(pageOf([change(4, 'item', itemJson('a', 'Shirt', worn: '2026-12-02'))], 'c4'));
    expect(await wears(), ['w1']);
    await apply(pageOf([change(5, 'item', itemJson('a', 'Shirt'))], 'c5'));
    expect(await wears(), isEmpty);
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

  PendingWrite create(String key, String id, String name, {String added = '2026-12-05T10:00:00Z'}) => PendingWrite(
      key: key, kind: 'create', itemId: id, fields: {'name': name, 'category': 'shirt'}, madeAt: DateTime.parse(added));

  test('W11: changes not sent yet keep their order, show in the list, and stay through a clear that keeps them', () async {
    final store = await openStore();
    await store.apply(pageOf([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'));
    await store.putPending(create('k1', 'n1', 'New coat'));
    await store.putPending(PendingWrite(key: 'k2', kind: 'update', itemId: 'a', fields: {'name': 'Linen shirt'},
        baseVersion: '0.1', before: {'name': 'Shirt'}, madeAt: DateTime.parse('2026-12-05T11:00:00Z')));
    await store.putPending(create('k1', 'n1', 'New wool coat')); // the same key replaces it in place
    expect((await store.pending()).map((w) => w.key), ['k1', 'k2']);
    expect((await store.items()).map((i) => (i.id, i.name)), [('a', 'Linen shirt'), ('n1', 'New wool coat')]);
    expect((await store.syncedItem('a'))!.name, 'Shirt');
    expect((await store.item('n1'))!.version, '');
    expect((await store.items(status: 'laundry')), isEmpty);
    await store.clear(keepPending: true);
    expect(await store.items(), hasLength(1)); // the new coat; the shirt waits for the next sync
    expect((await store.pending()).length, 2);
    await store.removePending('k1');
    await store.clear();
    expect(await store.pending(), isEmpty);
    await store.close();
  });

  test('W11: a version 1 store on the device gains the pending table and keeps its items', () async {
    final path = '${(await databaseFactoryFfi.getDatabasesPath())}/upgrade-test.db';
    await databaseFactoryFfi.deleteDatabase(path);
    final old = await databaseFactoryFfi.openDatabase(path, options: OpenDatabaseOptions(
      version: 1,
      onCreate: (db, _) async {
        for (final statement in SqliteWardrobeStore.schema.where((s) => !s.contains('pending'))) {
          await db.execute(statement);
        }
      },
    ));
    await old.close();
    final store = await SqliteWardrobeStore.open(databaseFactoryFfi, path);
    await store.apply(pageOf([change(1, 'item', itemJson('a', 'Shirt'))], 'c1'));
    await store.putPending(create('k1', 'n1', 'New coat'));
    expect((await store.items()).length, 2);
    await store.close();
    await databaseFactoryFfi.deleteDatabase(path);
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
