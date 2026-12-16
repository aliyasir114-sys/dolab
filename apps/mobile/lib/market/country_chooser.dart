import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../strings.dart';
import '../theme.dart';
import 'countries.dart';
import 'market_widgets.dart';

/// The person chooses the country they are in before using the market (phase 4e; Ali,
/// 2026-12-15: the market works in each user's own country). Filled in ahead from the phone's
/// region; nothing is saved until they press the button. The same form as the website's
/// (apps/web/components/country-form.tsx).
class CountryChooser extends StatefulWidget {
  const CountryChooser({super.key, required this.api, required this.onChosen, this.region});

  final ApiClient api;
  final ValueChanged<String> onChosen;

  /// The phone's region, for the first guess (the platform's own when not given).
  final String? region;

  @override
  State<CountryChooser> createState() => _CountryChooserState();
}

class _CountryChooserState extends State<CountryChooser> {
  late String? _country =
      guessCountry(null, widget.region ?? WidgetsBinding.instance.platformDispatcher.locale.countryCode);
  String? _fieldError;
  String? _error;
  bool _busy = false;

  Future<void> _save() async {
    final s = Strings.of(context);
    final country = _country;
    if (!isCountry(country)) {
      setState(() => _fieldError = s.market('countryPick'));
      return;
    }
    setState(() {
      _fieldError = null;
      _error = null;
      _busy = true;
    });
    try {
      final answer = await widget.api.send('PATCH', '/v1/me', json: {'country': country}) as Map<String, dynamic>?;
      if (!mounted) return;
      widget.onChosen(answer?['country'] as String? ?? country!);
    } on ApiError catch (error) {
      if (mounted) setState(() => _error = error.offline ? s.needsConnection : s.unexpected);
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    return Container(
      key: const Key('country-chooser'),
      padding: const EdgeInsets.all(DolabSpace.m),
      decoration: BoxDecoration(border: Border.all(color: DolabColors.primary)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(s.market('countryTitle'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          const SizedBox(height: DolabSpace.s),
          Text(s.market('countryIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
          const SizedBox(height: DolabSpace.m),
          CountryField(
            key: const Key('country'),
            value: _country,
            errorText: _fieldError,
            label: s.market('country'),
            onChanged: (value) => setState(() => _country = value),
          ),
          const SizedBox(height: DolabSpace.m),
          if (_error != null) MarketNote(_error!, key: const Key('country-error')),
          FilledButton(key: const Key('country-save'), onPressed: _busy ? null : _save, child: Text(s.market('countrySave'))),
        ],
      ),
    );
  }
}

/// Every country by its name in the screen's language, for the chooser and the account screen.
class CountryField extends StatelessWidget {
  const CountryField(
      {super.key, required this.value, required this.label, required this.onChanged, this.errorText, this.helperText});

  final String? value;
  final String label;
  final String? errorText;
  final String? helperText;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    final arabic = Strings.of(context).isArabic;
    return DropdownButtonFormField<String>(
      initialValue: isCountry(value) ? value : null,
      isExpanded: true,
      decoration: InputDecoration(labelText: label, errorText: errorText, helperText: helperText, helperMaxLines: 3),
      items: [
        for (final code in countryChoices(arabic: arabic))
          DropdownMenuItem(
            value: code,
            child: Text(countryName(code, arabic: arabic), key: Key('country-$code'), overflow: TextOverflow.ellipsis),
          ),
      ],
      onChanged: onChanged,
    );
  }
}
