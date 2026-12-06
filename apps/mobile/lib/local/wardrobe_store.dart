import 'package:dolab_api/dolab_api.dart';

/// The wardrobe as this device last synced it (G2): what the screens read, online or not.
///
/// Only what the sync carries: items, photo details, wear logs, the account settings and the
/// cursor. Never the profile (decision 16): there is no place for it here.
abstract class WardrobeStore {
  Future<String?> cursor();

  /// Apply one page of the sync and keep its cursor, all or nothing (plan 4.8.2).
  Future<void> apply(SyncPage page);

  /// Forget everything: after a 410 (full sync needed) and when signing out.
  Future<void> clear();

  /// Items in the order they were added, optionally only one status and/or matching `query`
  /// (name or type, any case).
  Future<List<ItemOut>> items({String? status, String? query});

  Future<ItemOut?> item(String id);

  Future<List<SyncPhoto>> photosOf(String itemId);

  Future<SettingsOut?> settings();
}

/// What a page does to the rows, the same for every store.
bool itemMatches(ItemOut item, {String? status, String? query}) {
  if (status != null && item.status != status) return false;
  final q = query?.trim().toLowerCase() ?? '';
  if (q.isEmpty) return true;
  return item.name.toLowerCase().contains(q) || item.category.toLowerCase().contains(q);
}

/// For widget tests: the same behaviour in memory.
class MemoryWardrobeStore implements WardrobeStore {
  final Map<String, ItemOut> _items = {};
  final Map<String, SyncPhoto> _photos = {};
  final Map<String, SyncWear> _wears = {};
  SettingsOut? _settings;
  String? _cursor;
  int clears = 0;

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
  Future<void> clear() async {
    clears++;
    _items.clear();
    _photos.clear();
    _wears.clear();
    _settings = null;
    _cursor = null;
  }

  @override
  Future<List<ItemOut>> items({String? status, String? query}) async {
    final list = _items.values.where((i) => itemMatches(i, status: status, query: query)).toList()
      ..sort((a, b) {
        final byDate = a.addedAt.compareTo(b.addedAt);
        return byDate != 0 ? byDate : a.id.compareTo(b.id);
      });
    return list;
  }

  @override
  Future<ItemOut?> item(String id) async => _items[id];

  @override
  Future<List<SyncPhoto>> photosOf(String itemId) async =>
      _photos.values.where((p) => p.itemId == itemId).toList()..sort((a, b) => a.createdAt.compareTo(b.createdAt));

  @override
  Future<SettingsOut?> settings() async => _settings;
}
