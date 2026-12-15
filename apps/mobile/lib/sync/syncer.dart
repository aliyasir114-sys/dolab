import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';

import '../api/api_client.dart';
import '../local/pending.dart';
import '../local/wardrobe_store.dart';

enum SyncOutcome { synced, offline, failed }

/// Why a change made offline was not saved.
enum DropReason {
  /// The item was deleted on the server meanwhile.
  deleted,

  /// Every field it changed was changed again later on another device; the later values stay.
  newerElsewhere,

  /// The server refused it (an item restored to an older version, a status it can no longer
  /// move to).
  refused,
}

/// A change made offline that the server did not take, for the wardrobe to say so.
class DroppedWrite {
  const DroppedWrite(this.itemName, this.reason);

  final String itemName;
  final DropReason reason;
}

/// Brings the device's copy up to date with GET /v1/sync (plan 4.8.2; step D2a), and sends
/// the changes made without a connection (W11).
///
/// Every page is applied with its cursor in one local transaction, so a cut connection only
/// means asking for the same page again. A 410 (another restore generation, a cursor older than
/// the kept deletion records) clears the copy and syncs from scratch; the changes not sent yet
/// stay. Without a connection the copy stays as it is. One pull at a time: a second caller
/// waits for the running one.
///
/// Changes made offline are sent after a pull, oldest first, each with its own Idempotency-Key,
/// then the copy is pulled again. On a field that another device changed after this change was
/// made, the later value stays (PRD §6: the latest change wins); on the rest, this change is
/// applied. A change to an item deleted meanwhile is dropped, so an old change never brings
/// back what was deleted. The order is kept: sending stops at the first change that cannot be
/// sent now (no connection, a server error) and starts there next time.
class Syncer {
  Syncer(this.api, this.store, {this.pageSize = 200});

  final ApiClient api;
  final WardrobeStore store;
  final int pageSize;
  Future<SyncOutcome>? _running;
  final List<DroppedWrite> _dropped = [];

  Future<SyncOutcome> pull() => _running ??= _pull().whenComplete(() => _running = null);

  /// The changes made offline that the server did not take since the last call.
  List<DroppedWrite> takeDropped() {
    final dropped = List.of(_dropped);
    _dropped.clear();
    return dropped;
  }

  Future<SyncOutcome> _pull() async {
    final pulled = await _pullPages();
    if (pulled != SyncOutcome.synced || (await store.pending()).isEmpty) return pulled;
    final pushed = await _push();
    final again = await _pullPages();
    return pushed == SyncOutcome.synced ? again : pushed;
  }

  Future<SyncOutcome> _pullPages() async {
    try {
      await _pages();
      return SyncOutcome.synced;
    } on ApiError catch (error) {
      if (error.status == 410) {
        await store.clear(keepPending: true);
        try {
          await _pages();
          return SyncOutcome.synced;
        } on ApiError catch (again) {
          return again.offline ? SyncOutcome.offline : SyncOutcome.failed;
        }
      }
      return error.offline ? SyncOutcome.offline : SyncOutcome.failed;
    }
  }

  Future<void> _pages() async {
    while (true) {
      final cursor = await store.cursor();
      final answer = await api.send('GET', '/v1/sync', query: {
        if (cursor != null) 'cursor': cursor,
        'limit': '$pageSize',
      });
      final page = SyncPage.fromJson(answer! as Map<String, dynamic>);
      await store.apply(page);
      if (!page.hasMore) return;
    }
  }

  Future<SyncOutcome> _push() async {
    for (final write in await store.pending()) {
      final name = '${write.fields['name'] ?? (await store.item(write.itemId))?.name ?? ''}';
      try {
        if (write.isCreate) {
          await api.send('POST', '/v1/items',
              json: {...write.fields, 'id': write.itemId}, headers: {'Idempotency-Key': write.key});
        } else {
          final server = await store.syncedItem(write.itemId);
          if (server == null) {
            await _drop(write, name, DropReason.deleted);
            continue;
          }
          final fields = stillToSend(write, server);
          if (fields.isEmpty) {
            await _drop(write, server.name, DropReason.newerElsewhere);
            continue;
          }
          await api.send('PATCH', '/v1/items/${write.itemId}',
              json: {...fields, 'base_version': write.baseVersion}, headers: {'Idempotency-Key': write.key});
        }
        await store.removePending(write.key);
      } on ApiError catch (error) {
        // Not refused: try again later, in the same order.
        if (error.offline) return SyncOutcome.offline;
        if (error.code == 'idempotency_key_reused') {
          // The key was used already, so this change was saved before its answer was lost.
          await store.removePending(write.key);
          continue;
        }
        if (error.status >= 500 || error.status == 429 || error.status == 401 || error.status == 403) {
          return SyncOutcome.failed;
        }
        await _drop(write, name, error.status == 404 ? DropReason.deleted : DropReason.refused);
      }
    }
    return SyncOutcome.synced;
  }

  Future<void> _drop(PendingWrite write, String name, DropReason reason) async {
    await store.removePending(write.key);
    _dropped.add(DroppedWrite(name, reason));
  }
}

/// The fields of an offline [write] to send, given the item as the server has it now: all of
/// them, except a field that another device changed after the write was made (its later value
/// stays). A field that already holds this write's value is kept, so a change whose answer was
/// lost is sent again unchanged and its Idempotency-Key answers as before.
Map<String, Object?> stillToSend(PendingWrite write, ItemOut server) {
  if (server.version == write.baseVersion || !server.updatedAt.isAfter(write.madeAt)) return write.fields;
  final now = server.toJson();
  String key(Object? value) => jsonEncode(value);
  return {
    for (final MapEntry(key: field, :value) in write.fields.entries)
      if (key(now[field]) == key(write.before[field]) || key(now[field]) == key(value)) field: value,
  };
}
