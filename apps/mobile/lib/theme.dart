import 'package:material_ui/material_ui.dart';

/// DOLAB design system v1.0 (apps/web/app/theme.css, approved by Ali on 2026-11-29): black,
/// white and greys only, an 8 pt grid. IBM Plex Sans Arabic for Arabic screens; Space Grotesk
/// for English ones, falling back to IBM Plex Sans Arabic for any Arabic inside them (Space
/// Grotesk has no Arabic letters), as the website does.
class DolabColors {
  static const primary = Color(0xFF080808);
  static const background = Color(0xFFF5F5F5);
  static const surface = Color(0xFFF5F5F5);
  static const textMain = Color(0xFF080808);
  static const textSecondary = Color(0xFF5E5E5E);
  static const placeholder = Color(0xFF6E6E6E);
  static const border = Color(0xFFD9D9D9);
  static const fieldBorder = Color(0xFF858585);
  static const disabled = Color(0xFFE6E6E6);
  static const textDisabled = Color(0xFFA8A8A8);
}

/// Greys only, between the two DOLAB colours: the website's (apps/web/app/theme.css, app.css).
class DolabGradients {
  static const photo = RadialGradient(
    center: Alignment(0, -0.24),
    radius: 0.75,
    colors: [Color(0xFFF5F5F5), Color(0xFFE2E2E2), Color(0xFFCDCDCD)],
    stops: [0, 0.7, 1],
  );

  static LinearGradient garment(String tone) => LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: switch (tone) {
          'dark' => const [Color(0xFF4C4C4C), Color(0xFF0C0C0C)],
          'mid' => const [Color(0xFFA2A2A2), Color(0xFF5A5A5A)],
          _ => const [Color(0xFFF5F5F5), Color(0xFFC4C4C4)],
        },
      );
}

class DolabSpace {
  static const xs = 4.0;
  static const s = 8.0;
  static const m = 16.0;
  static const l = 24.0;
  static const xl = 32.0;
  static const xxl = 40.0;
}

ThemeData dolabTheme({bool arabic = true}) {
  const scheme = ColorScheme(
    brightness: Brightness.light,
    primary: DolabColors.primary,
    onPrimary: DolabColors.background,
    secondary: DolabColors.textSecondary,
    onSecondary: DolabColors.background,
    error: DolabColors.primary,
    onError: DolabColors.background,
    surface: DolabColors.surface,
    onSurface: DolabColors.textMain,
    outline: DolabColors.fieldBorder,
    outlineVariant: DolabColors.border,
  );
  final field = OutlineInputBorder(
    borderRadius: BorderRadius.zero,
    borderSide: const BorderSide(color: DolabColors.fieldBorder),
  );
  return ThemeData(
    useMaterial3: true,
    fontFamily: arabic ? 'IBMPlexSansArabic' : 'SpaceGrotesk',
    fontFamilyFallback: const ['IBMPlexSansArabic'],
    colorScheme: scheme,
    scaffoldBackgroundColor: DolabColors.background,
    appBarTheme: const AppBarTheme(
      backgroundColor: DolabColors.background,
      foregroundColor: DolabColors.textMain,
      elevation: 0,
      centerTitle: true,
    ),
    inputDecorationTheme: InputDecorationTheme(
      border: field,
      enabledBorder: field,
      focusedBorder: field.copyWith(borderSide: const BorderSide(color: DolabColors.primary, width: 2)),
      errorBorder: field.copyWith(borderSide: const BorderSide(color: DolabColors.primary, width: 2)),
      focusedErrorBorder: field.copyWith(borderSide: const BorderSide(color: DolabColors.primary, width: 2)),
      hintStyle: const TextStyle(color: DolabColors.placeholder),
      contentPadding: const EdgeInsets.symmetric(horizontal: DolabSpace.m, vertical: DolabSpace.m),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: DolabColors.primary,
        foregroundColor: DolabColors.background,
        disabledBackgroundColor: DolabColors.disabled,
        disabledForegroundColor: DolabColors.textDisabled,
        minimumSize: const Size.fromHeight(48),
        shape: const RoundedRectangleBorder(),
      ),
    ),
    snackBarTheme: SnackBarThemeData(
      backgroundColor: DolabColors.primary,
      // This style replaces the theme's, so it names the fonts again.
      contentTextStyle: TextStyle(
        fontFamily: arabic ? 'IBMPlexSansArabic' : 'SpaceGrotesk',
        fontFamilyFallback: const ['IBMPlexSansArabic'],
        color: DolabColors.background,
        fontWeight: FontWeight.w600,
      ),
      actionTextColor: DolabColors.background,
      shape: const RoundedRectangleBorder(),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(foregroundColor: DolabColors.textMain, minimumSize: const Size(44, 44)),
    ),
  );
}
