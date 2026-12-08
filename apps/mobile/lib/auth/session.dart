import 'package:dolab_api/dolab_api.dart';
import 'package:flutter/foundation.dart';

import '../api/api_client.dart';

enum SessionState { starting, signedOut, signedIn }

/// Whether someone is signed in, and the account actions that change it. The screens listen to
/// it; the API client tells it when the server ended the session.
class Session extends ChangeNotifier {
  Session(this.api, {this.onEnd}) {
    api.onSignedOut = _ended;
  }

  final ApiClient api;

  /// Run when the session ends, by signing out or because the server ended it: the device's
  /// copy of the wardrobe is cleared, so the next person to sign in on it sees only their own.
  final Future<void> Function()? onEnd;
  SessionState _state = SessionState.starting;

  SessionState get state => _state;

  /// At launch: signed in if the stored refresh token is still good. Without a connection the
  /// stored token is trusted for now (the wardrobe can be read offline from G2 on) and checked
  /// again with the next request.
  Future<void> restore() async {
    try {
      _set(await api.renew() ? SessionState.signedIn : SessionState.signedOut);
    } on ApiError {
      final stored = await api.tokens.readRefreshToken();
      _set(stored == null ? SessionState.signedOut : SessionState.signedIn);
    }
  }

  Future<void> signIn(String email, String password) async {
    await api.signIn(email, password);
    _set(SessionState.signedIn);
  }

  /// Create the account, then sign in with it.
  Future<void> register(String email, String password, {required String locale, String timezone = 'UTC'}) async {
    await api.send('POST', '/v1/auth/register',
        json: RegisterIn(email: email, password: password, locale: locale, timezone: timezone).toJson(), auth: false);
    await signIn(email, password);
  }

  Future<void> requestReset(String email) async {
    await api.send('POST', '/v1/auth/password/forgot', json: ForgotPasswordIn(email: email).toJson(), auth: false);
  }

  Future<void> resetPassword(String code, String newPassword) async {
    await api.send('POST', '/v1/auth/password/reset',
        json: ResetPasswordIn(token: code, newPassword: newPassword).toJson(), auth: false);
  }

  /// Delete the account and everything it owns (A6), then forget it here. The server writes its
  /// deletion record first; if it cannot, nothing is deleted (503) and this throws.
  Future<void> deleteAccount() async {
    await api.send('DELETE', '/v1/me');
    await api.forget();
    await onEnd?.call();
    _set(SessionState.signedOut);
  }

  Future<void> signOut() async {
    await api.signOut();
    await onEnd?.call();
    _set(SessionState.signedOut);
  }

  Future<void> _ended() async {
    await onEnd?.call();
    _set(SessionState.signedOut);
  }

  void _set(SessionState next) {
    if (next == _state) return;
    _state = next;
    notifyListeners();
  }
}
