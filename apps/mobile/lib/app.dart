import 'package:material_ui/material_ui.dart';

import 'auth/session.dart';
import 'services.dart';
import 'screens/sign_in_screen.dart';
import 'strings.dart';
import 'theme.dart';
import 'wardrobe/wardrobe_screen.dart';

/// The app: Arabic (RTL) and English (LTR), black and white, the account screens until someone
/// is signed in.
class DolabApp extends StatefulWidget {
  const DolabApp({super.key, required this.session, required this.services, this.initialLocale});

  final Session session;
  final Services services;

  /// The display language at launch; the device's if null (decision 17).
  final Locale? initialLocale;

  @override
  State<DolabApp> createState() => _DolabAppState();
}

class _DolabAppState extends State<DolabApp> {
  static const supported = [Locale('ar'), Locale('en')];
  Locale? _locale;

  @override
  void initState() {
    super.initState();
    _locale = widget.initialLocale;
  }

  void _switchLanguage(BuildContext context) {
    final current = Localizations.localeOf(context);
    setState(() => _locale = current.languageCode == 'ar' ? const Locale('en') : const Locale('ar'));
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      onGenerateTitle: (context) => Strings.of(context).appName,
      theme: dolabTheme(),
      // The font follows the screen's language (lib/theme.dart).
      builder: (context, child) => Theme(
        data: dolabTheme(arabic: Localizations.localeOf(context).languageCode == 'ar'),
        child: child ?? const SizedBox.shrink(),
      ),
      locale: _locale,
      supportedLocales: supported,
      localeResolutionCallback: (device, _) =>
          device != null && device.languageCode == 'en' ? const Locale('en') : const Locale('ar'),
      // Material, Cupertino and widgets strings (directions included), from material_ui.
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: ListenableBuilder(
        listenable: widget.session,
        builder: (context, _) => switch (widget.session.state) {
          SessionState.starting => const Scaffold(body: Center(child: CircularProgressIndicator())),
          SessionState.signedOut =>
            SignInScreen(session: widget.session, onSwitchLanguage: () => _switchLanguage(context)),
          SessionState.signedIn => WardrobeScreen(
              session: widget.session,
              services: widget.services,
              onSwitchLanguage: () => _switchLanguage(context),
            ),
        },
      ),
    );
  }
}
