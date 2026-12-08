import 'package:material_ui/material_ui.dart';

import '../strings.dart';
import '../theme.dart';

/// The frame of the account screens (design/Main.dc.html): the language switch, the DOLAB
/// name in both scripts, the tagline, then the form.
class AuthLayout extends StatelessWidget {
  const AuthLayout({super.key, required this.title, required this.onSwitchLanguage, required this.children});

  final String title;
  final VoidCallback onSwitchLanguage;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        actions: [
          TextButton(
            onPressed: onSwitchLanguage,
            child: Text(s.switchLanguage),
          ),
        ],
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(DolabSpace.l),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const _Brand(),
                  const SizedBox(height: DolabSpace.s),
                  Text(s.tagline, textAlign: TextAlign.center, style: const TextStyle(color: DolabColors.textSecondary)),
                  const SizedBox(height: DolabSpace.xl),
                  ...children,
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _Brand extends StatelessWidget {
  const _Brand();

  @override
  Widget build(BuildContext context) {
    return Semantics(
      header: true,
      label: 'دولاب DOLAB',
      child: const ExcludeSemantics(
        child: Column(
          children: [
            Text('دولاب', textDirection: TextDirection.rtl, style: TextStyle(fontSize: 32, fontWeight: FontWeight.w700)),
            Text('DOLAB', textDirection: TextDirection.ltr, style: TextStyle(fontSize: 14, letterSpacing: 4)),
          ],
        ),
      ),
    );
  }
}

/// A message under a form: what went wrong, or what happened.
class FormMessage extends StatelessWidget {
  const FormMessage(this.text, {super.key});

  final String? text;

  @override
  Widget build(BuildContext context) {
    final message = text;
    if (message == null) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: DolabSpace.m),
      child: Semantics(
        liveRegion: true,
        child: Text(message, style: const TextStyle(fontWeight: FontWeight.w600)),
      ),
    );
  }
}

bool looksLikeEmail(String value) => RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(value.trim());
