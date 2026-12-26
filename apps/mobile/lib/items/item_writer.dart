import 'package:dolab_api/dolab_api.dart';
import 'package:flutter/foundation.dart';

import '../api/api_client.dart';
import '../local/pending.dart';
import '../local/wardrobe_store.dart';
import '../sync/syncer.dart';
import 'ids.dart';

/// What happened to a change sent to the server.
enum WriteOutcome {
  /// Saved.
  saved,

  /// Saved, and it replaced what another device had changed first (decision 6a).
  replaced,

  /// Not saved: the item changed in a way that makes this version unusable (a restore, a
  /// version the server does not know). The device's copy was brought up to date; look again.
  reloaded,

  /// Kept on the device without a connection; sent with the next sync (W11).
  queued,
}

/// The wardrobe's writes (G3). Each write carries an Idempotency-Key and is sent again once,
/// with the same key, if the connection drops on the way (step D3); then the device's copy is
/// synced, so the screens read what the server now has.
///
/// Adding and editing an item also work without a connection (W11): the change is kept on the
/// device with its key, shown at once, and sent by the next sync ([Syncer]). Wearing, photos and
/// deleting an item that the server has still need a connection.
class ItemWriter {
  ItemWriter(this.api, this.syncer, {String Function()? ids, DateTime Function()? now})
      : _ids = ids ?? newUuid,
        _now = now ?? DateTime.now;

  final ApiClient api;
  final Syncer syncer;
  final String Function() _ids;

  /// Counts the wears taken back. "Undo" stays on screen after its page is left, so the
  /// wardrobe listens here to show the item as it is again.
  final ValueNotifier<int> undone = ValueNotifier(0);
  final DateTime Function() _now;

  /// Add an item, named on the device. Without a connection it is kept on the device
  /// ([queued]) and sent by the next sync.
  Future<({String id, bool queued})> create(Map<String, Object?> fields) async {
    final id = _ids();
    final key = _ids();
    try {
      await _keyed(key, (headers) => api.send('POST', '/v1/items', json: {...fields, 'id': id}, headers: headers));
    } on ApiError catch (error) {
      if (!error.offline) rethrow;
      await store.putPending(PendingWrite(key: key, kind: 'create', itemId: id, fields: fields, madeAt: _now()));
      return (id: id, queued: true);
    }
    await syncer.pull();
    return (id: id, queued: false);
  }

  /// Change fields of an item, based on the version on screen. Without a connection, or while
  /// an earlier change to the item waits to be sent, the change joins it on the device.
  Future<WriteOutcome> update(ItemOut item, Map<String, Object?> fields) async {
    final waiting = (await store.pending()).where((w) => w.itemId == item.id).firstOrNull;
    if (waiting != null) {
      await store.putPending(waiting.withFields(fields, before: _before(item, fields)));
      await syncer.pull();
      final sent = !(await store.pending()).any((w) => w.itemId == item.id);
      return sent ? WriteOutcome.saved : WriteOutcome.queued;
    }
    final key = _ids();
    try {
      final answer = await _keyed(key, (headers) => api.send('PATCH', '/v1/items/${item.id}',
          json: {...fields, 'base_version': item.version}, headers: headers));
      await syncer.pull();
      final conflicts = (answer! as Map<String, dynamic>)['conflicts'] as List<dynamic>? ?? const [];
      return conflicts.isEmpty ? WriteOutcome.saved : WriteOutcome.replaced;
    } on ApiError catch (error) {
      if (error.offline) {
        await store.putPending(PendingWrite(key: key, kind: 'update', itemId: item.id, fields: fields,
            baseVersion: item.version, before: _before(item, fields), madeAt: _now()));
        return WriteOutcome.queued;
      }
      if (error.status == 409 && (error.code == 'stale_generation' || error.code == 'unknown_version')) {
        await syncer.pull();
        return WriteOutcome.reloaded;
      }
      rethrow;
    }
  }

  /// Whether the item exists only on this device so far (added offline, not sent yet).
  Future<bool> onlyOnDevice(String itemId) async =>
      (await store.pending()).any((w) => w.itemId == itemId && w.isCreate);

  WardrobeStore get store => syncer.store;

  Map<String, Object?> _before(ItemOut item, Map<String, Object?> fields) {
    final now = item.toJson();
    return {for (final field in fields.keys) field: now[field]};
  }

  /// Record that the item was worn today (once a day; available items only: 409 otherwise).
  /// Returns the item as it is now; its [ItemOut.lastWornAt] is the day the server counted.
  Future<ItemOut> wear(String itemId) async {
    final answer = await api.send('POST', '/v1/items/$itemId/wear', json: const <String, Object?>{});
    await syncer.pull();
    return ItemOut.fromJson(answer! as Map<String, dynamic>);
  }

  /// Take back the wear of [day], the item's latest (409 for an earlier one). Safe to repeat.
  Future<void> undoWear(String itemId, String day) async {
    await api.send('DELETE', '/v1/items/$itemId/wear/$day');
    await syncer.pull();
    undone.value++;
  }

  /// Delete the item, its photos and its history, for good. Gone already counts as done, and
  /// so does an item that was only on this device. Its changes not sent yet go with it.
  Future<void> delete(String itemId) async {
    final waiting = (await store.pending()).where((w) => w.itemId == itemId).toList();
    final onlyHere = waiting.any((w) => w.isCreate);
    try {
      await api.send('DELETE', '/v1/items/$itemId');
    } on ApiError catch (error) {
      if (error.status != 404 && !(error.offline && onlyHere)) rethrow;
    }
    for (final write in waiting) {
      await store.removePending(write.key);
    }
    await syncer.pull();
  }

  Future<void> addPhoto(String itemId, List<int> bytes, String filename, String contentType) async {
    await _keyed(_ids(), (headers) => api.upload('/v1/items/$itemId/photos',
        bytes: bytes, filename: filename, contentType: contentType, headers: headers));
    await syncer.pull();
  }

  /// Read the colours and quality of a photo that is not saved yet (phase 2). The server keeps
  /// nothing; the answer is a suggestion for the form.
  Future<PhotoAnalysisOut> analyze(List<int> bytes, String filename, String contentType) async {
    final answer = await api.upload('/v1/photos/analyze', bytes: bytes, filename: filename, contentType: contentType);
    return PhotoAnalysisOut.fromJson(answer! as Map<String, dynamic>);
  }

  Future<void> deletePhoto(String itemId, String photoId) async {
    try {
      await api.send('DELETE', '/v1/items/$itemId/photos/$photoId');
    } on ApiError catch (error) {
      if (error.status != 404) rethrow;
    }
    await syncer.pull();
  }

  /// Send with the Idempotency-Key [key]; if the connection drops, once more with the same key.
  Future<Object?> _keyed(String key, Future<Object?> Function(Map<String, String> headers) send) async {
    final headers = {'Idempotency-Key': key};
    try {
      return await send(headers);
    } on ApiError catch (error) {
      if (!error.offline) rethrow;
      return send(headers);
    }
  }
}
