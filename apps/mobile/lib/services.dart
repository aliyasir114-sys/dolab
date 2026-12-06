import 'api/api_client.dart';
import 'items/item_writer.dart';
import 'items/photo_source.dart';
import 'local/wardrobe_store.dart';
import 'sync/syncer.dart';

/// What the screens work with, made once at launch (lib/main.dart) or by a test.
class Services {
  Services({required this.api, required this.store, required this.photos, Syncer? syncer, ItemWriter? writer})
      : syncer = syncer ?? Syncer(api, store) {
    this.writer = writer ?? ItemWriter(api, this.syncer);
  }

  final ApiClient api;
  final WardrobeStore store;
  final Syncer syncer;
  final PhotoSource photos;
  late final ItemWriter writer;
}
