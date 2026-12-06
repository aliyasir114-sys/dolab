import 'package:material_ui/material_ui.dart';

import '../auth/session.dart';
import '../strings.dart';
import '../theme.dart';
import '../widgets/auth_layout.dart';
import 'errors.dart';
import 'forgot_password_screen.dart';
import 'register_screen.dart';

class SignInScreen extends StatefulWidget {
  const SignInScreen({super.key, required this.session, required this.onSwitchLanguage});

  final Session session;
  final VoidCallback onSwitchLanguage;

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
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
    if (!looksLikeEmail(_email.text)) {
      setState(() => _message = s.badEmail);
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await widget.session.signIn(_email.text.trim(), _password.text);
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
      title: s.signInTitle,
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
          autofillHints: const [AutofillHints.password],
          decoration: InputDecoration(labelText: s.password),
          onSubmitted: (_) => _submit(),
        ),
        FormMessage(_message),
        const SizedBox(height: DolabSpace.l),
        FilledButton(
          key: const Key('submit'),
          onPressed: _busy ? null : _submit,
          child: Text(s.signIn),
        ),
        const SizedBox(height: DolabSpace.s),
        TextButton(
          onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
            builder: (_) => ForgotPasswordScreen(session: widget.session, onSwitchLanguage: widget.onSwitchLanguage),
          )),
          child: Text(s.forgot),
        ),
        TextButton(
          key: const Key('to-register'),
          onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
            builder: (_) => RegisterScreen(session: widget.session, onSwitchLanguage: widget.onSwitchLanguage),
          )),
          child: Text('${s.noAccount} ${s.signUpTitle}'),
        ),
        const SizedBox(height: DolabSpace.l),
        Text(s.oneAccount, textAlign: TextAlign.center, style: const TextStyle(color: DolabColors.textSecondary)),
      ],
    );
  }
}
