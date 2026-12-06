import 'dart:convert';

import 'package:dolab_api/dolab_api.dart';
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
        {String status = 'available', String category = 'shirt', String added = '2026-12-01T10:00:00Z', int version = 1}) =>
    {
      'id': id, 'name': name, 'category': category, 'status': status, 'primary_color': 'white',
      'secondary_colors': <String>[], 'color_confidence': null, 'color_confirmed': false,
      'purchase_date': null, 'purchase_price': null, 'currency': null, 'cost_per_wear': null,
      'wear_count': 0, 'last_worn_at': null, 'added_at': added, 'updated_at': added,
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
