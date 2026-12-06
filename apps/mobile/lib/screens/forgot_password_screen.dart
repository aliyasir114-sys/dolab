import 'package:material_ui/material_ui.dart';

import '../auth/session.dart';
import '../strings.dart';
import '../theme.dart';
import '../widgets/auth_layout.dart';
import 'errors.dart';

/// Ask for a reset code by email, then set a new password with it (A5).
class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key, required this.session, required this.onSwitchLanguage});

  final Session session;
  final VoidCallback onSwitchLanguage;

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _email = TextEditingController();
  final _code = TextEditingController();
  final _password = TextEditingController();
  bool _haveCode = false;
  bool _done = false;
  bool _busy = false;
  String? _message;

  @override
  void dispose() {
    _email.dispose();
    _code.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _run(Future<void> Function() action, String success) async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await action();
      if (mounted) setState(() => _message = success);
    } catch (error) {
      if (mounted) setState(() => _message = accountError(s, error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _send() {
    final s = Strings.of(context);
    if (!looksLikeEmail(_email.text)) {
      setState(() => _message = s.badEmail);
      return;
    }
    _run(() => widget.session.requestReset(_email.text.trim()), s.codeSent);
  }

  void _reset() {
    final s = Strings.of(context);
    if (_password.text.length < 8) {
      setState(() => _message = s.shortPassword);
      return;
    }
    _run(() async {
      await widget.session.resetPassword(_code.text.trim(), _password.text);
      _done = true;
    }, s.resetDone);
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final List<Widget> form;
    if (_done) {
      form = [
        FormMessage(_message),
        const SizedBox(height: DolabSpace.l),
        FilledButton(onPressed: () => Navigator.of(context).pop(), child: Text(s.backToSignIn)),
      ];
    } else if (!_haveCode) {
      form = [
        Text(s.forgotIntro),
        const SizedBox(height: DolabSpace.m),
        TextField(
          key: const Key('email'),
          controller: _email,
          keyboardType: TextInputType.emailAddress,
          textDirection: TextDirection.ltr,
          decoration: InputDecoration(labelText: s.email),
        ),
        FormMessage(_message),
        const SizedBox(height: DolabSpace.l),
        FilledButton(key: const Key('submit'), onPressed: _busy ? null : _send, child: Text(s.sendCode)),
        TextButton(onPressed: () => setState(() {
          _haveCode = true;
          _message = null;
        }), child: Text(s.haveCode)),
      ];
    } else {
      form = [
        TextField(
          key: const Key('code'),
          controller: _code,
          textDirection: TextDirection.ltr,
          decoration: InputDecoration(labelText: s.code),
        ),
        const SizedBox(height: DolabSpace.m),
        TextField(
          key: const Key('password'),
          controller: _password,
          obscureText: true,
          autofillHints: const [AutofillHints.newPassword],
          decoration: InputDecoration(labelText: s.newPassword, helperText: s.passwordHint),
        ),
        FormMessage(_message),
        const SizedBox(height: DolabSpace.l),
        FilledButton(key: const Key('submit'), onPressed: _busy ? null : _reset, child: Text(s.resetSubmit)),
      ];
    }
    return AuthLayout(
      title: _haveCode ? s.resetTitle : s.forgotTitle,
      onSwitchLanguage: widget.onSwitchLanguage,
      children: [
        ...form,
        if (!_done)
          TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(s.backToSignIn)),
      ],
    );
  }
}
