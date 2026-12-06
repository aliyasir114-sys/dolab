import 'package:material_ui/material_ui.dart';

import '../auth/session.dart';
import '../strings.dart';
import '../theme.dart';
import '../widgets/auth_layout.dart';
import 'errors.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key, required this.session, required this.onSwitchLanguage});

  final Session session;
  final VoidCallback onSwitchLanguage;

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _email = TextEditingController();
  final _password = TextEditingController();
  String? _message;
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final s = Strings.of(context);
    final locale = Localizations.localeOf(context).languageCode;
    if (!looksLikeEmail(_email.text)) {
      setState(() => _message = s.badEmail);
      return;
    }
    if (_password.text.length < 8) {
      setState(() => _message = s.shortPassword);
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      // The account's language (for its emails) starts as the screen's (decision 17).
      await widget.session.register(_email.text.trim(), _password.text, locale: locale);
      if (mounted) Navigator.of(context).popUntil((route) => route.isFirst);
    } catch (error) {
      if (mounted) setState(() => _message = accountError(s, error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    return AuthLayout(
      title: s.signUpTitle,
      onSwitchLanguage: widget.onSwitchLanguage,
      children: [
        TextField(
          key: const Key('email'),
          controller: _email,
          keyboardType: TextInputType.emailAddress,
          autofillHints: const [AutofillHints.email],
          textDirection: TextDirection.ltr,
          decoration: InputDecoration(labelText: s.email),
        ),
        const SizedBox(height: DolabSpace.m),
        TextField(
          key: const Key('password'),
          controller: _password,
          obscureText: true,
          autofillHints: const [AutofillHints.newPassword],
          decoration: InputDecoration(labelText: s.password, helperText: s.passwordHint),
          onSubmitted: (_) => _submit(),
        ),
        FormMessage(_message),
        const SizedBox(height: DolabSpace.l),
        FilledButton(key: const Key('submit'), onPressed: _busy ? null : _submit, child: Text(s.signUp)),
        const SizedBox(height: DolabSpace.s),
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: Text('${s.haveAccount} ${s.signInTitle}'),
        ),
      ],
    );
  }
}
