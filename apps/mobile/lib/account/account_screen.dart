import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../auth/session.dart';
import '../services.dart';
import '../strings.dart';
import '../items/unworn.dart';
import '../market/country_chooser.dart';
import '../market/market.dart';
import '../theme.dart';
import 'profile_screen.dart';

/// My account (design/Profile.dc.html, settings and privacy): the account's settings, the
/// profile, a copy of my data, signing out and deleting the account.
class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key, required this.session, required this.services});

  final Session session;
  final Services services;

  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  final _timezone = TextEditingController();
  final _current = TextEditingController();
  final _next = TextEditingController();
  String _locale = 'ar';
  int _unwornDays = unwornDefaultDays;
  // The country, for the market (phase 4e): shown only while the market is open.
  String? _country;
  bool _marketOpen = false;
  String? _version;
  String? _message;
  bool _busy = false;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _loadSettings();
    marketStatus(_api).then((status) {
      if (mounted) setState(() => _marketOpen = status.open);
    });
  }

  @override
  void dispose() {
    _timezone.dispose();
    _current.dispose();
    _next.dispose();
    super.dispose();
  }

  Future<void> _loadSettings() async {
    try {
      final answer = await _api.send('GET', '/v1/me/settings') as Map<String, dynamic>;
      if (!mounted) return;
      setState(() {
        _locale = answer['locale'] as String;
        _timezone.text = answer['timezone'] as String;
        _unwornDays = (answer['unworn_days'] as num?)?.toInt() ?? unwornDefaultDays;
        _country = answer['country'] as String?;
        _version = answer['version'] as String;
      });
    } on ApiError catch (error) {
      if (mounted) setState(() => _message = error.offline ? Strings.of(context).needsConnection : null);
    }
  }

  Future<void> _run(Future<String?> Function(Strings s) action) async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    String? message;
    try {
      message = await action(s);
    } on ApiError catch (error) {
      message = error.offline ? s.needsConnection : s.unexpected;
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
  }

  Future<void> _saveSettings() => _run((s) async {
        final version = _version;
        if (version == null) return s.needsConnection;
        try {
          final answer = await _api.send('PATCH', '/v1/me/settings',
              json: {
                'locale': _locale,
                'timezone': _timezone.text.trim(),
                'unworn_days': _unwornDays,
                if (_country != null) 'country': _country,
                'base_version': version,
              },
              headers: {'Idempotency-Key': _key()}) as Map<String, dynamic>;
          _version = answer['version'] as String;
          await widget.services.syncer.pull();
          final conflicts = answer['conflicts'] as List<dynamic>? ?? const [];
          return conflicts.isEmpty ? s.settingsSaved : s.settingsReplaced;
        } on ApiError catch (error) {
          if (error.status == 422) return s.badTimezone;
          if (error.status == 409) {
            await _loadSettings();
            return s.changedElsewhere;
          }
          rethrow;
        }
      });

  /// Change the password (A7). Other devices are signed out; this one stays signed in.
  Future<void> _changePassword() => _run((s) async {
        if (_current.text.isEmpty) return s.required;
        if (_next.text.length < 8) return s.shortPassword;
        try {
          await _api.changePassword(_current.text, _next.text);
          _current.clear();
          _next.clear();
          return s.passwordChanged;
        } on ApiError catch (error) {
          if (error.status == 403) return s.wrongCurrent;
          if (error.status == 422) return s.shortPassword;
          if (error.status == 429) return s.tooManyAttempts;
          rethrow;
        }
      });

  Future<void> _export() => _run((s) async {
        try {
          final data = await _api.send('GET', '/v1/me/export');
          final bytes = utf8.encode(const JsonEncoder.withIndent('  ').convert(data));
          await widget.services.files.share(bytes, 'dolab-export.json', 'application/json');
          return null;
        } on ApiError catch (error) {
          if (error.status == 429 || error.status == 503) return s.exportBusy;
          rethrow;
        }
      });

  Future<void> _deleteAccount() async {
    final s = Strings.of(context);
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(s.deleteAccountTitle),
        content: Text(s.deleteAccountBody),
        shape: const RoundedRectangleBorder(),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: Text(s.cancel)),
          TextButton(
            key: const Key('confirm'),
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(s.deleteAccountConfirm),
          ),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    final navigator = Navigator.of(context);
    await _run((s) async {
      try {
        await widget.session.deleteAccount();
        navigator.popUntil((route) => route.isFirst);
        return null;
      } on ApiError catch (error) {
        if (error.status == 503) return s.deleteUnavailable;
        rethrow;
      }
    });
  }

  Future<void> _signOut() async {
    final navigator = Navigator.of(context);
    await widget.session.signOut();
    navigator.popUntil((route) => route.isFirst);
  }

  /// A new key for each settings save (step D3).
  String _key() => widget.services.newId();

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final outlined = OutlinedButton.styleFrom(
      foregroundColor: DolabColors.textMain,
      side: const BorderSide(color: DolabColors.primary),
      shape: const RoundedRectangleBorder(),
      minimumSize: const Size.fromHeight(48),
    );
    return Scaffold(
      appBar: AppBar(title: Text(s.account)),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          if (_message != null)
            Container(
              margin: const EdgeInsets.only(bottom: DolabSpace.m),
              padding: const EdgeInsets.all(DolabSpace.m),
              decoration: BoxDecoration(border: Border.all(color: DolabColors.primary)),
              child: Semantics(liveRegion: true, child: Text(_message!, key: const Key('account-message'))),
            ),
          OutlinedButton(
            key: const Key('open-profile'),
            style: outlined,
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
              builder: (_) => ProfileScreen(api: _api, newId: widget.services.newId),
            )),
            child: Text(s.profileTitle),
          ),
          const SizedBox(height: DolabSpace.l),
          Text(s.settings, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          const SizedBox(height: DolabSpace.m),
          DropdownButtonFormField<String>(
            key: const Key('locale'),
            initialValue: _locale,
            decoration: InputDecoration(labelText: s.accountLanguage, helperText: s.accountLanguageHint),
            items: [
              DropdownMenuItem(value: 'ar', child: Text(s.arabic)),
              DropdownMenuItem(value: 'en', child: Text(s.english)),
            ],
            onChanged: (value) => setState(() => _locale = value ?? _locale),
          ),
          const SizedBox(height: DolabSpace.m),
          TextField(
            key: const Key('timezone'),
            controller: _timezone,
            textDirection: TextDirection.ltr,
            decoration: InputDecoration(labelText: s.timezone, helperText: s.timezoneHint),
          ),
          const SizedBox(height: DolabSpace.m),
          // Keyed by the loaded version, so the field shows the saved period once it arrives.
          KeyedSubtree(
            key: ValueKey('unworn-$_version'),
            child: DropdownButtonFormField<int>(
              key: const Key('unworn-days'),
              initialValue: _unwornDays,
              isExpanded: true,
              decoration: InputDecoration(labelText: s.unwornSetting, helperText: s.unwornHint, helperMaxLines: 3),
              items: [
                for (final days in unwornChoicesWith(_unwornDays))
                  DropdownMenuItem(value: days, child: Text(s.daysCount(days))),
              ],
              onChanged: (value) => setState(() => _unwornDays = value ?? _unwornDays),
            ),
          ),
          if (_marketOpen) ...[
            const SizedBox(height: DolabSpace.m),
            KeyedSubtree(
              key: ValueKey('country-$_version'),
              child: CountryField(
                key: const Key('account-country'),
                value: _country,
                label: s.accountCountry,
                helperText: s.accountCountryHint,
                onChanged: (value) => setState(() => _country = value ?? _country),
              ),
            ),
          ],
          const SizedBox(height: DolabSpace.m),
          FilledButton(key: const Key('save-settings'), onPressed: _busy ? null : _saveSettings, child: Text(s.saveSettings)),
          const SizedBox(height: DolabSpace.xl),
          Text(s.passwordTitle, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          const SizedBox(height: DolabSpace.m),
          TextField(
            key: const Key('current-password'),
            controller: _current,
            obscureText: true,
            autocorrect: false,
            enableSuggestions: false,
            autofillHints: const [AutofillHints.password],
            decoration: InputDecoration(labelText: s.currentPassword),
          ),
          const SizedBox(height: DolabSpace.m),
          TextField(
            key: const Key('new-password'),
            controller: _next,
            obscureText: true,
            autocorrect: false,
            enableSuggestions: false,
            autofillHints: const [AutofillHints.newPassword],
            decoration: InputDecoration(labelText: s.newPassword, helperText: s.passwordHint),
          ),
          const SizedBox(height: DolabSpace.m),
          FilledButton(key: const Key('change-password'), onPressed: _busy ? null : _changePassword, child: Text(s.changePassword)),
          const SizedBox(height: DolabSpace.xl),
          Text(s.privacy, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          const SizedBox(height: DolabSpace.s),
          Text(s.exportHint, style: const TextStyle(color: DolabColors.textSecondary)),
          const SizedBox(height: DolabSpace.s),
          OutlinedButton(key: const Key('export'), style: outlined, onPressed: _busy ? null : _export, child: Text(s.exportButton)),
          const SizedBox(height: DolabSpace.l),
          OutlinedButton(key: const Key('account-sign-out'), style: outlined, onPressed: _busy ? null : _signOut, child: Text(s.signOut)),
          const SizedBox(height: DolabSpace.xl),
          TextButton(
            key: const Key('delete-account'),
            onPressed: _busy ? null : _deleteAccount,
            child: Text(s.deleteAccount, style: const TextStyle(decoration: TextDecoration.underline)),
          ),
        ],
      ),
    );
  }
}
