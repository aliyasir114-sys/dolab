import 'package:material_ui/material_ui.dart';

import '../auth/session.dart';
import '../strings.dart';
import '../theme.dart';

/// Signed in. The wardrobe takes this place in G2 (docs/proposals/step-g-android.md).
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.session, required this.onSwitchLanguage});

  final Session session;
  final VoidCallback onSwitchLanguage;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _busy = false;

  Future<void> _signOut() async {
    setState(() => _busy = true);
    try {
      await widget.session.signOut();
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(s.appName),
        actions: [TextButton(onPressed: widget.onSwitchLanguage, child: Text(s.switchLanguage))],
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(DolabSpace.l),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(s.wardrobeSoon, key: const Key('home-note')),
              const Spacer(),
              OutlinedButton(
                key: const Key('sign-out'),
                onPressed: _busy ? null : _signOut,
                style: OutlinedButton.styleFrom(
                  foregroundColor: DolabColors.textMain,
                  side: const BorderSide(color: DolabColors.primary),
                  shape: const RoundedRectangleBorder(),
                  minimumSize: const Size.fromHeight(48),
                ),
                child: Text(s.signOut),
              ),
              const SizedBox(height: DolabSpace.m),
              Text(s.madeInSudan, textAlign: TextAlign.center, style: const TextStyle(color: DolabColors.textSecondary)),
            ],
          ),
        ),
      ),
    );
  }
}
