import 'account/file_sharer.dart';
import 'api/api_client.dart';
import 'items/ids.dart';
import 'items/item_writer.dart';
import 'items/photo_source.dart';
import 'local/wardrobe_store.dart';
import 'sync/syncer.dart';

/// What the screens work with, made once at launch (lib/main.dart) or by a test.
class Services {
  Services({
    required this.api,
    required this.store,
    required this.photos,
    required this.files,
    Syncer? syncer,
    ItemWriter? writer,
    this.newId = newUuid,
    this.now = DateTime.now,
  })
      : syncer = syncer ?? Syncer(api, store) {
    this.writer = writer ?? ItemWriter(api, this.syncer);
  }

  final ApiClient api;
  final WardrobeStore store;
  final Syncer syncer;
  final PhotoSource photos;
  final FileSharer files;
  late final ItemWriter writer;

  /// A new UUID: an Idempotency-Key, or an id made on the device.
  final String Function() newId;

  /// The time now; a test can fix it.
  final DateTime Function() now;
}
