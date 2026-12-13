import 'package:dolab_api/dolab_api.dart';

import '../api/api_client.dart';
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
}

/// The wardrobe's writes (G3). They need a connection: the trial syncs while connected and
/// reads offline (decision 5). Each write carries an Idempotency-Key and is sent again once,
/// with the same key, if the connection drops on the way (step D3); then the device's copy is
/// synced, so the screens read what the server now has.
class ItemWriter {
  ItemWriter(this.api, this.syncer, {String Function()? ids}) : _ids = ids ?? newUuid;

  final ApiClient api;
  final Syncer syncer;
  final String Function() _ids;

  /// Add an item, named on the device. Returns its id.
  Future<String> create(Map<String, Object?> fields) async {
    final id = _ids();
    await _keyed((headers) => api.send('POST', '/v1/items', json: {...fields, 'id': id}, headers: headers));
    await syncer.pull();
    return id;
  }

  /// Change fields of an item, based on the version on screen.
  Future<WriteOutcome> update(ItemOut item, Map<String, Object?> fields) async {
    try {
      final answer = await _keyed((headers) => api.send('PATCH', '/v1/items/${item.id}',
          json: {...fields, 'base_version': item.version}, headers: headers));
      await syncer.pull();
      final conflicts = (answer! as Map<String, dynamic>)['conflicts'] as List<dynamic>? ?? const [];
      return conflicts.isEmpty ? WriteOutcome.saved : WriteOutcome.replaced;
    } on ApiError catch (error) {
      if (error.status == 409 && (error.code == 'stale_generation' || error.code == 'unknown_version')) {
        await syncer.pull();
        return WriteOutcome.reloaded;
      }
      rethrow;
    }
  }

  /// Record that the item was worn today (once a day; available items only: 409 otherwise).
  Future<void> wear(String itemId) async {
    await api.send('POST', '/v1/items/$itemId/wear', json: const <String, Object?>{});
    await syncer.pull();
  }

  /// Delete the item, its photos and its history, for good. Gone already counts as done.
  Future<void> delete(String itemId) async {
    try {
      await api.send('DELETE', '/v1/items/$itemId');
    } on ApiError catch (error) {
      if (error.status != 404) rethrow;
    }
    await syncer.pull();
  }

  Future<void> addPhoto(String itemId, List<int> bytes, String filename, String contentType) async {
    await _keyed((headers) => api.upload('/v1/items/$itemId/photos',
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

  /// Send with a new Idempotency-Key; if the connection drops, once more with the same key.
  Future<Object?> _keyed(Future<Object?> Function(Map<String, String> headers) send) async {
    final headers = {'Idempotency-Key': _ids()};
    try {
      return await send(headers);
    } on ApiError catch (error) {
      if (!error.offline) rethrow;
      return send(headers);
    }
  }
}
