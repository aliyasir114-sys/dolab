import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'heritage.dart';

/// World Heritage (PRD 4.6, H1; notice #210; design/Heritage.dc.html): the countries in
/// alphabetical order in the screen's language, found by name, each with its dresses' names.
class HeritageScreen extends StatefulWidget {
  const HeritageScreen({super.key, required this.services});

  final Services services;

  @override
  State<HeritageScreen> createState() => _HeritageScreenState();
}

class _HeritageScreenState extends State<HeritageScreen> {
  late final _library = HeritageLibrary(widget.services.api, widget.services.store);
  final _query = TextEditingController();
  HeritageAllOut? _content;
  bool _loaded = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _query.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    HeritageAllOut? content;
    String? error;
    try {
      content = await _library.load();
    } on ApiError {
      error = 'unexpected';
    }
    if (!mounted) return;
    final s = Strings.of(context);
    setState(() {
      _content = content;
      _loaded = true;
      _error = error != null ? s.unexpected : (content == null ? s.heritage('offline') : null);
    });
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final content = _content;
    final rows = content == null ? <HeritageRow>[] : heritageRows(content.countries, arabic: s.isArabic);
    final shown = findCountries(rows, _query.text);
    return Scaffold(
      appBar: AppBar(title: Text(s.heritage('title'))),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          key: const Key('heritage-list'),
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.heritage('intro'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            TextField(
              key: const Key('heritage-search'),
              controller: _query,
              maxLength: 60,
              decoration: InputDecoration(labelText: s.heritage('search'), counterText: ''),
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: DolabSpace.m),
            if (!_loaded)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (_error != null) Text(_error!, key: const Key('heritage-error')),
            if (content != null && shown.isEmpty) Text(s.heritage('none'), key: const Key('heritage-none')),
            if (shown.isNotEmpty)
              DecoratedBox(
                decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
                child: Column(children: [
                  for (final (index, row) in shown.indexed) ...[
                    if (index > 0) const Divider(height: 1, color: DolabColors.border),
                    ListTile(
                      key: Key('heritage-${row.country.country}'),
                      title: Text(row.name, style: const TextStyle(fontWeight: FontWeight.w700)),
                      subtitle: Text(row.dresses, style: const TextStyle(color: DolabColors.textSecondary)),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                        builder: (_) => HeritageCountryScreen(entry: row.country),
                      )),
                    ),
                  ],
                ]),
              ),
            if (content != null) ...[
              const SizedBox(height: DolabSpace.s),
              Text('${s.heritageShown(shown.length, rows.length)}. ${s.heritage('more')}',
                  key: const Key('heritage-count'), style: const TextStyle(color: DolabColors.textSecondary)),
            ],
          ],
        ),
      ),
    );
  }
}

/// One country's traditional dress (PRD 4.6, H2): origin, occasions and how it is worn, with the
/// published sources each entry was written from.
class HeritageCountryScreen extends StatelessWidget {
  const HeritageCountryScreen({super.key, required this.entry});

  final HeritageCountry entry;

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final arabic = s.isArabic;
    return Scaffold(
      appBar: AppBar(title: Text(heritageCountryName(entry.country, arabic: arabic))),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          for (final dress in entry.dresses)
            Container(
              key: Key('dress-${dress.key}'),
              margin: const EdgeInsets.only(bottom: DolabSpace.m),
              padding: const EdgeInsets.all(DolabSpace.m),
              decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(inLanguage(dress.name, arabic: arabic),
                      style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
                  for (final (label, text) in [
                    (s.heritage('origin'), dress.origin),
                    (s.heritage('occasions'), dress.occasions),
                    (s.heritage('howToWear'), dress.howToWear),
                  ]) ...[
                    const SizedBox(height: DolabSpace.m),
                    Text(label, style: const TextStyle(fontWeight: FontWeight.w700)),
                    const SizedBox(height: DolabSpace.xs),
                    Text(inLanguage(text, arabic: arabic), style: const TextStyle(height: 1.6)),
                  ],
                  const SizedBox(height: DolabSpace.m),
                  Text(s.heritage('sources'), style: const TextStyle(fontWeight: FontWeight.w700)),
                  for (final source in dress.sources) ...[
                    const SizedBox(height: DolabSpace.xs),
                    // The address is shown to copy: this app opens no web pages itself.
                    SelectableText('${source.title}\n${source.url}',
                        style: const TextStyle(fontSize: 13, color: DolabColors.textSecondary)),
                  ],
                ],
              ),
            ),
        ],
      ),
    );
  }
}
