import 'package:dolab_api/dolab_api.dart';

import '../api/api_client.dart';
import '../local/wardrobe_store.dart';

enum SyncOutcome { synced, offline, failed }

/// Brings the device's copy up to date with GET /v1/sync (plan 4.8.2; step D2a).
///
/// Every page is applied with its cursor in one local transaction, so a cut connection only
/// means asking for the same page again. A 410 (another restore generation, a cursor older than
/// the kept deletion records) clears the copy and syncs from scratch. Without a connection the
/// copy stays as it is. One pull at a time: a second caller waits for the running one.
class Syncer {
  Syncer(this.api, this.store, {this.pageSize = 200});

  final ApiClient api;
  final WardrobeStore store;
  final int pageSize;
  Future<SyncOutcome>? _running;

  Future<SyncOutcome> pull() => _running ??= _pull().whenComplete(() => _running = null);

  Future<SyncOutcome> _pull() async {
    try {
      await _pages();
      return SyncOutcome.synced;
    } on ApiError catch (error) {
      if (error.status == 410) {
        await store.clear();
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
}
