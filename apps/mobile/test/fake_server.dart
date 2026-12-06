import 'dart:convert';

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
