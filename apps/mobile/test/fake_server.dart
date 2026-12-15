import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/account/file_sharer.dart';
import 'package:dolab_mobile/api/api_client.dart';
import 'package:dolab_mobile/items/item_writer.dart';
import 'package:dolab_mobile/items/photo_source.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:dolab_mobile/services.dart';
import 'package:dolab_mobile/sync/syncer.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

/// A stand-in for the API: answers by "METHOD /path", and records what was sent.
class FakeServer {
  final Map<String, List<http.Response Function(http.Request)>> _answers = {};
  final List<http.Request> sent = [];

  void on(String route, http.Response Function(http.Request) answer) =>
      _answers.putIfAbsent(route, () => []).add(answer);

  void json(String route, int status, Object? body) =>
      on(route, (_) => http.Response(body == null ? '' : jsonEncode(body), status,
          headers: {'content-type': 'application/json; charset=utf-8'}));

  MockClient get client => MockClient((request) async {
        sent.add(request);
        final queue = _answers['${request.method} ${request.url.path}'];
        if (queue == null || queue.isEmpty) {
          return http.Response('{"detail":"no fake answer"}', 599);
        }
        return (queue.length > 1 ? queue.removeAt(0) : queue.first)(request);
      });

  List<String> get routes => sent.map((r) => '${r.method} ${r.url.path}').toList();
}

Map<String, Object> tokens(String access, String refresh) =>
    {'access_token': access, 'refresh_token': refresh, 'token_type': 'bearer', 'expires_in': 900};

Map<String, Object?> itemJson(String id, String name,
        {String status = 'available', String category = 'shirt', String added = '2026-12-01T10:00:00Z', String? worn, int version = 1}) =>
    {
      'id': id, 'name': name, 'category': category, 'status': status, 'primary_color': 'white',
      'secondary_colors': <String>[], 'color_confidence': null, 'color_confirmed': false,
      'purchase_date': null, 'purchase_price': null, 'currency': null, 'cost_per_wear': null,
      'wear_count': 0, 'last_worn_at': worn, 'added_at': added, 'updated_at': added,
      'cover_thumb_url': null, 'version': '0.$version',
    };

Map<String, Object?> change(int seq, String type, Object? body) => {
      'seq': seq, 'type': type, 'item': null, 'photo': null, 'wear': null, 'deleted': null, 'settings': null,
      type: body,
    };

Map<String, Object?> page(List<Object?> changes, String next, {bool more = false}) =>
    {'changes': changes, 'next_cursor': next, 'has_more': more};

http.Response jsonResponse(Object? body, [int status = 200]) =>
    http.Response(jsonEncode(body), status, headers: {'content-type': 'application/json; charset=utf-8'});

SyncPage pageFrom(Map<String, Object?> json) => SyncPage.fromJson(json);

class FakePhotos implements PhotoSource {
  PickedPhoto? next = const PickedPhoto([1, 2, 3], 'shirt.jpg', 'image/jpeg');
  final List<PhotoFrom> asked = [];

  @override
  Future<PickedPhoto?> pick(PhotoFrom from) async {
    asked.add(from);
    return next;
  }
}

class FakeFiles implements FileSharer {
  final List<(List<int>, String, String)> shared = [];

  @override
  Future<void> share(List<int> bytes, String filename, String mimeType) async =>
      shared.add((bytes, filename, mimeType));
}

/// The tests' fixed day, so whether an item counts as not worn lately never depends on the date.
DateTime testNow() => DateTime(2026, 12, 15, 12);

Services servicesFor(ApiClient api, WardrobeStore store,
    {PhotoSource? photos, FileSharer? files, String Function()? ids, DateTime Function()? now}) {
  final syncer = Syncer(api, store);
  return Services(api: api, store: store, photos: photos ?? FakePhotos(), files: files ?? FakeFiles(),
      syncer: syncer, writer: ItemWriter(api, syncer, ids: ids), now: now ?? testNow);
}
