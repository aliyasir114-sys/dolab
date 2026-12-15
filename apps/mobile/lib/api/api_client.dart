import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:dolab_api/dolab_api.dart';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

import '../auth/token_store.dart';

/// An answer of the API that is not a success: its status, and its `code` when the API gave
/// one (`{"detail": {"code": ...}}`, e.g. stale_generation).
class ApiError implements Exception {
  ApiError(this.status, {this.code, this.detail});

  /// 0: the server could not be reached.
  final int status;
  final String? code;
  final Object? detail;

  bool get offline => status == 0;

  @override
  String toString() => 'ApiError($status${code == null ? '' : ', $code'})';
}

/// The DOLAB API over HTTP (contract: services/api/openapi.json).
///
/// The access token stays in memory; the refresh token is in the [TokenStore] (plan 4.1). A
/// request answered 401 renews the pair once and is sent again; requests that meet a 401 at
/// the same moment wait for the same renewal. A refused renewal (the session ended, the
/// password changed) clears the store and calls [onSignedOut].
class ApiClient {
  ApiClient({required this.baseUrl, required this.tokens, http.Client? client, this.onSignedOut})
      : _http = client ?? http.Client();

  final Uri baseUrl;
  final TokenStore tokens;
  final http.Client _http;
  void Function()? onSignedOut;

  String? _access;
  Future<bool>? _renewing;

  static const timeout = Duration(seconds: 30);

  bool get hasAccessToken => _access != null;

  /// Sign in: keeps the new pair.
  Future<void> signIn(String email, String password) async {
    final answer = await send('POST', '/v1/auth/login',
        json: LoginIn(email: email, password: password).toJson(), auth: false);
    await _keep(TokenOut.fromJson(answer! as Map<String, dynamic>));
  }

  /// Change the password while signed in (A7): the server signs out every other session and
  /// answers with a new pair for this one, which is kept.
  Future<void> changePassword(String current, String next) async {
    final answer = await send('POST', '/v1/me/password',
        json: ChangePasswordIn(currentPassword: current, newPassword: next).toJson());
    await _keep(TokenOut.fromJson(answer! as Map<String, dynamic>));
  }

  /// A new pair from the stored refresh token. False if there is none or it was refused.
  Future<bool> renew() {
    return _renewing ??= _renew().whenComplete(() => _renewing = null);
  }

  Future<bool> _renew() async {
    final refresh = await tokens.readRefreshToken();
    if (refresh == null) return false;
    try {
      final answer = await send('POST', '/v1/auth/refresh',
          json: RefreshIn(refreshToken: refresh).toJson(), auth: false);
      await _keep(TokenOut.fromJson(answer! as Map<String, dynamic>));
      return true;
    } on ApiError catch (error) {
      if (error.offline || error.status >= 500) rethrow; // not refused: try again later
      await forget();
      onSignedOut?.call();
      return false;
    }
  }

  /// End this session on the server (best effort) and forget it here.
  Future<void> signOut() async {
    final refresh = await tokens.readRefreshToken();
    if (refresh != null) {
      try {
        await send('POST', '/v1/auth/logout', json: RefreshIn(refreshToken: refresh).toJson(), auth: false);
      } on ApiError {
        // Signed out here either way; the server ends the session when its token expires.
      }
    }
    await forget();
  }

  Future<void> forget() async {
    _access = null;
    await tokens.clear();
  }

  Future<void> _keep(TokenOut pair) async {
    _access = pair.accessToken;
    await tokens.writeRefreshToken(pair.refreshToken);
  }

  /// Send a request and return the decoded JSON answer (null when there is none). Throws
  /// [ApiError] for anything but a 2xx.
  Future<Object?> send(
    String method,
    String path, {
    Object? json,
    Map<String, String>? query,
    Map<String, String>? headers,
    bool auth = true,
  }) {
    return _exchange(() {
      final request = http.Request(method, baseUrl.resolve(path).replace(queryParameters: query));
      if (json != null) {
        request.headers['Content-Type'] = 'application/json';
        request.body = jsonEncode(json);
      }
      return request;
    }, headers: headers, auth: auth);
  }

  /// Send a file as multipart/form-data, in the field `file` (a photo upload).
  Future<Object?> upload(
    String path, {
    required List<int> bytes,
    required String filename,
    required String contentType,
    Map<String, String>? headers,
  }) {
    return _exchange(() {
      final parts = contentType.split('/');
      return http.MultipartRequest('POST', baseUrl.resolve(path))
        ..files.add(http.MultipartFile.fromBytes('file', bytes,
            filename: filename, contentType: MediaType(parts.first, parts.last)));
    }, headers: headers, auth: true);
  }

  Future<Object?> _exchange(http.BaseRequest Function() build,
      {Map<String, String>? headers, required bool auth}) async {
    if (auth && _access == null && !await renew()) {
      throw ApiError(401);
    }
    var response = await _once(build(), headers: headers, auth: auth);
    if (auth && response.statusCode == 401) {
      if (!await renew()) throw ApiError(401);
      response = await _once(build(), headers: headers, auth: auth);
    }
    final body = response.body.isEmpty ? null : jsonDecode(utf8.decode(response.bodyBytes));
    if (response.statusCode >= 200 && response.statusCode < 300) return body;
    final detail = body is Map<String, dynamic> ? body['detail'] : null;
    final code = detail is Map<String, dynamic> ? detail['code'] as String? : null;
    throw ApiError(response.statusCode, code: code, detail: detail);
  }

  Future<http.Response> _once(http.BaseRequest request, {Map<String, String>? headers, required bool auth}) async {
    request.headers['Accept'] = 'application/json';
    if (headers != null) request.headers.addAll(headers);
    if (auth && _access != null) request.headers['Authorization'] = 'Bearer $_access';
    try {
      return await http.Response.fromStream(await _http.send(request).timeout(timeout));
    } on SocketException {
      throw ApiError(0);
    } on TimeoutException {
      throw ApiError(0);
    } on http.ClientException {
      throw ApiError(0);
    }
  }
}
