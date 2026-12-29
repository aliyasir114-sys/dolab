import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';
import 'package:sqflite/sqflite.dart';

import 'pending.dart';
import 'wardrobe_store.dart';

/// The wardrobe store on the device, in SQLite (sqflite). Each synced row is kept as the JSON
/// the API sent, with the columns the screens filter and sort on beside it.
class SqliteWardrobeStore extends WardrobeStore {
  SqliteWardrobeStore._(this._db);

  final Database _db;

  static const version = 2;

  /// Every table of the store. The profile is not one of them (decision 16; test P6).
  static const schema = <String>[
    'CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)',
    'CREATE TABLE items (id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, '
        'status TEXT NOT NULL, added_at TEXT NOT NULL, seq INTEGER NOT NULL, json TEXT NOT NULL)',
    'CREATE INDEX ix_items_added ON items (added_at, id)',
    'CREATE TABLE photos (id TEXT PRIMARY KEY, item_id TEXT NOT NULL, created_at TEXT NOT NULL, '
        'seq INTEGER NOT NULL, json TEXT NOT NULL)',
    'CREATE INDEX ix_photos_item ON photos (item_id)',
    'CREATE TABLE wears (id TEXT PRIMARY KEY, item_id TEXT NOT NULL, worn_on TEXT NOT NULL, '
        'seq INTEGER NOT NULL, json TEXT NOT NULL)',
    'CREATE INDEX ix_wears_item ON wears (item_id)',
    ..._pendingSchema,
  ];

  /// Version 2 (W11): changes made without a connection, in the order they were made. A change
  /// is the JSON of a [PendingWrite]: item fields only, never the profile.
  static const _pendingSchema = <String>[
    'CREATE TABLE pending (key TEXT PRIMARY KEY, seq INTEGER NOT NULL, json TEXT NOT NULL)',
  ];

  static Future<SqliteWardrobeStore> open(DatabaseFactory factory, String path) async {
    final db = await factory.openDatabase(path,
        options: OpenDatabaseOptions(
          version: version,
          onCreate: (db, _) async {
            for (final statement in schema) {
              await db.execute(statement);
            }
          },
          onUpgrade: (db, from, _) async {
            if (from < 2) {
              for (final statement in _pendingSchema) {
                await db.execute(statement);
              }
            }
          },
        ));
    return SqliteWardrobeStore._(db);
  }

  Future<void> close() => _db.close();

  /// Names of every table and column, for the check that no profile field is stored (P6).
  Future<List<String>> tablesAndColumns() async {
    final names = <String>[];
    final tables = await _db.rawQuery("SELECT name FROM sqlite_master WHERE type = 'table'");
    for (final row in tables) {
      final table = row['name']! as String;
      names.add(table);
      for (final column in await _db.rawQuery('PRAGMA table_info($table)')) {
        names.add('$table.${column['name']}');
      }
    }
    return names;
  }

  @override
  Future<String?> cursor() async {
    final rows = await _db.query('meta', where: 'key = ?', whereArgs: ['cursor']);
    return rows.isEmpty ? null : rows.first['value']! as String;
  }

  @override
  Future<void> apply(SyncPage page) async {
    await _db.transaction((txn) async {
      for (final change in page.changes) {
        switch (change.type) {
          case 'item':
            final item = change.item!;
            await txn.insert('items', {
              'id': item.id, 'name': item.name, 'category': item.category, 'status': item.status,
              'added_at': item.addedAt.toUtc().toIso8601String(), 'seq': change.seq,
              'json': jsonEncode(item.toJson()),
            }, conflictAlgorithm: ConflictAlgorithm.replace);
            // A wear taken back has no deletion record: only an item's latest day can go, so any
            // wear after its last day is gone (services/api/app/routers/items.py, undo_wear).
            await txn.delete('wears', where: 'item_id = ? AND worn_on > ?', whereArgs: [item.id, item.lastWornAt ?? '']);
          case 'photo':
            final photo = change.photo!;
            await txn.insert('photos', {
              'id': photo.id, 'item_id': photo.itemId, 'created_at': photo.createdAt.toUtc().toIso8601String(),
              'seq': change.seq, 'json': jsonEncode(photo.toJson()),
            }, conflictAlgorithm: ConflictAlgorithm.replace);
          case 'wear':
            final wear = change.wear!;
            await txn.insert('wears', {
              'id': wear.id, 'item_id': wear.itemId, 'worn_on': wear.wornOn, 'seq': change.seq,
              'json': jsonEncode(wear.toJson()),
            }, conflictAlgorithm: ConflictAlgorithm.replace);
          case 'settings':
            await _put(txn, 'settings', jsonEncode(change.settings!.toJson()));
          case 'deleted':
            final gone = change.deleted!;
            if (gone.entityType == 'item') {
              // The item's photos and wear logs go with it (decision D-Q3).
              await txn.delete('photos', where: 'item_id = ?', whereArgs: [gone.entityId]);
              await txn.delete('wears', where: 'item_id = ?', whereArgs: [gone.entityId]);
              await txn.delete('items', where: 'id = ?', whereArgs: [gone.entityId]);
            } else {
              await txn.delete('photos', where: 'id = ?', whereArgs: [gone.entityId]);
            }
          default:
            throw StateError('unknown change type ${change.type}');
        }
      }
      // In the same transaction: a page is applied and remembered together, or not at all.
      await _put(txn, 'cursor', page.nextCursor);
    });
  }

  Future<void> _put(DatabaseExecutor db, String key, String value) =>
      db.insert('meta', {'key': key, 'value': value}, conflictAlgorithm: ConflictAlgorithm.replace);

  @override
  Future<void> clear({bool keepPending = false}) async {
    await _db.transaction((txn) async {
      for (final table in ['items', 'photos', 'wears', 'meta', if (!keepPending) 'pending']) {
        await txn.delete(table);
      }
    });
  }

  @override
  Future<String?> heritage() async {
    final rows = await _db.query('meta', columns: ['value'], where: 'key = ?', whereArgs: ['heritage']);
    return rows.isEmpty ? null : rows.first['value'] as String;
  }

  @override
  Future<void> putHeritage(String json) => _put(_db, 'heritage', json);

  @override
  Future<List<ItemOut>> syncedItems() async {
    final rows = await _db.query('items', columns: ['json'], orderBy: 'added_at, id');
    // Filters and search run in Dart, on the items with the pending changes on top: SQLite's
    // lower() knows ASCII letters only, and a wardrobe is hundreds of rows, not millions.
    return rows.map((r) => ItemOut.fromJson(jsonDecode(r['json']! as String) as Map<String, dynamic>)).toList();
  }

  @override
  Future<ItemOut?> syncedItem(String id) async {
    final rows = await _db.query('items', columns: ['json'], where: 'id = ?', whereArgs: [id]);
    return rows.isEmpty ? null : ItemOut.fromJson(jsonDecode(rows.first['json']! as String) as Map<String, dynamic>);
  }

  @override
  Future<List<SyncPhoto>> photosOf(String itemId) async {
    final rows = await _db.query('photos', columns: ['json'], where: 'item_id = ?', whereArgs: [itemId],
        orderBy: 'created_at, id');
    return rows.map((r) => SyncPhoto.fromJson(jsonDecode(r['json']! as String) as Map<String, dynamic>)).toList();
  }

  @override
  Future<SettingsOut?> settings() async {
    final rows = await _db.query('meta', where: 'key = ?', whereArgs: ['settings']);
    return rows.isEmpty
        ? null
        : SettingsOut.fromJson(jsonDecode(rows.first['value']! as String) as Map<String, dynamic>);
  }

  @override
  Future<List<PendingWrite>> pending() async {
    final rows = await _db.query('pending', columns: ['json'], orderBy: 'seq');
    return rows.map((r) => PendingWrite.decode(r['json']! as String)).toList();
  }

  @override
  Future<void> putPending(PendingWrite write) async {
    await _db.transaction((txn) async {
      final updated = await txn.update('pending', {'json': write.encode()}, where: 'key = ?', whereArgs: [write.key]);
      if (updated > 0) return;
      final last = await txn.rawQuery('SELECT COALESCE(MAX(seq), 0) AS seq FROM pending');
      await txn.insert('pending', {'key': write.key, 'seq': (last.first['seq']! as int) + 1, 'json': write.encode()});
    });
  }

  @override
  Future<void> removePending(String key) async {
    await _db.delete('pending', where: 'key = ?', whereArgs: [key]);
  }
}
