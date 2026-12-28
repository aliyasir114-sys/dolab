import 'package:dolab_api/dolab_api.dart';

import 'pending.dart';

/// The wardrobe as this device last synced it (G2): what the screens read, online or not.
///
/// Only what the sync carries: items, photo details, wear logs, the account settings and the
/// cursor. Never the profile (decision 16): there is no place for it here.
abstract class WardrobeStore {
  Future<String?> cursor();

  /// Apply one page of the sync and keep its cursor, all or nothing (plan 4.8.2).
  Future<void> apply(SyncPage page);

  /// Forget everything: when signing out, with the changes not sent yet. After a 410 (full
  /// sync needed) the synced copy goes but [keepPending] keeps the changes made offline: the
  /// server decides what becomes of them when they are sent.
  Future<void> clear({bool keepPending = false});

  /// The items as the server last sent them, in the order they were added.
  Future<List<ItemOut>> syncedItems();

  Future<ItemOut?> syncedItem(String id);

  /// Items in the order they were added, with the changes not sent yet on top (W11),
  /// optionally only one status and/or matching `query` (name or type, any case).
  Future<List<ItemOut>> items({String? status, String? query}) async {
    final all = withPending(await syncedItems(), await pending());
    return all.where((i) => itemMatches(i, status: status, query: query)).toList();
  }

  Future<ItemOut?> item(String id) async {
    final synced = await syncedItem(id);
    final mine = (await pending()).where((w) => w.itemId == id).toList();
    final shown = withPending([if (synced != null) synced], mine);
    return shown.isEmpty ? null : shown.single;
  }

  Future<List<SyncPhoto>> photosOf(String itemId);

  Future<SettingsOut?> settings();

  /// Changes made without a connection, oldest first (W11).
  Future<List<PendingWrite>> pending();

  /// Keep a change, or replace the one with the same key where it stands in the order.
  Future<void> putPending(PendingWrite write);

  Future<void> removePending(String key);

  /// The World Heritage content as the server last sent it (GET /v1/heritage/all, notice #210),
  /// for reading without a connection. Not the person's data: the same for everyone.
  Future<String?> heritage();

  Future<void> putHeritage(String json);
}

/// What a page does to the rows, the same for every store.
bool itemMatches(ItemOut item, {String? status, String? query}) {
  if (status != null && item.status != status) return false;
  final q = query?.trim().toLowerCase() ?? '';
  if (q.isEmpty) return true;
  return item.name.toLowerCase().contains(q) || item.category.toLowerCase().contains(q);
}

/// For widget tests: the same behaviour in memory.
class MemoryWardrobeStore extends WardrobeStore {
  final Map<String, ItemOut> _items = {};
  final Map<String, SyncPhoto> _photos = {};
  final Map<String, SyncWear> _wears = {};
  final List<PendingWrite> _pending = [];
  SettingsOut? _settings;
  String? _cursor;
  String? _heritage;
  int clears = 0;

  @override
  Future<String?> heritage() async => _heritage;

  @override
  Future<void> putHeritage(String json) async => _heritage = json;

  @override
  Future<String?> cursor() async => _cursor;

  @override
  Future<void> apply(SyncPage page) async {
    for (final change in page.changes) {
      switch (change.type) {
        case 'item':
          _items[change.item!.id] = change.item!;
        case 'photo':
          _photos[change.photo!.id] = change.photo!;
        case 'wear':
          _wears[change.wear!.id] = change.wear!;
        case 'settings':
          _settings = change.settings;
        case 'deleted':
          final gone = change.deleted!;
          if (gone.entityType == 'item') {
            _items.remove(gone.entityId);
            _photos.removeWhere((_, p) => p.itemId == gone.entityId);
            _wears.removeWhere((_, w) => w.itemId == gone.entityId);
          } else {
            _photos.remove(gone.entityId);
          }
      }
    }
    _cursor = page.nextCursor;
  }

  @override
  Future<void> clear({bool keepPending = false}) async {
    clears++;
    if (!keepPending) _pending.clear();
    _items.clear();
    _photos.clear();
    _wears.clear();
    _settings = null;
    _cursor = null;
  }

  @override
  Future<List<ItemOut>> syncedItems() async => _items.values.toList()
    ..sort((a, b) {
      final byDate = a.addedAt.compareTo(b.addedAt);
      return byDate != 0 ? byDate : a.id.compareTo(b.id);
    });

  @override
  Future<ItemOut?> syncedItem(String id) async => _items[id];

  @override
  Future<List<SyncPhoto>> photosOf(String itemId) async =>
      _photos.values.where((p) => p.itemId == itemId).toList()..sort((a, b) => a.createdAt.compareTo(b.createdAt));

  @override
  Future<SettingsOut?> settings() async => _settings;

  @override
  Future<List<PendingWrite>> pending() async => List.of(_pending);

  @override
  Future<void> putPending(PendingWrite write) async {
    final at = _pending.indexWhere((w) => w.key == write.key);
    if (at < 0) {
      _pending.add(write);
    } else {
      _pending[at] = write;
    }
  }

  @override
  Future<void> removePending(String key) async => _pending.removeWhere((w) => w.key == key);
}
