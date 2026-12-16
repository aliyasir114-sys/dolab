import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'listing_screen.dart';
import 'market.dart';
import 'market_widgets.dart';
import 'my_listings_screen.dart';
import 'conversation_screen.dart';
import 'country_chooser.dart';
import 'orders_screen.dart';
import 'reports_screen.dart';
import 'review_screen.dart';

/// The market (phase 4, part 4c): published listings, newest first, searched by a word in the
/// title and the condition. It needs a connection and says so without one.
class MarketScreen extends StatefulWidget {
  const MarketScreen({super.key, required this.services, this.reviewer = false, this.country});

  final Services services;

  /// The country this account chose (phase 4e); without one the screen asks for it first.
  final String? country;

  /// This account reviews listings: the screen links to the review list and to the reports.
  final bool reviewer;

  @override
  State<MarketScreen> createState() => _MarketScreenState();
}

class _MarketScreenState extends State<MarketScreen> {
  /// The server's page size (services/api/app/routers/listings.py PAGE).
  static const page = 50;

  final _q = TextEditingController();
  String? _kind;
  List<ListingOut> _listings = const [];
  bool _loading = true;
  bool _more = false;
  String? _error;
  int _unread = 0;
  late bool _needCountry = widget.country == null;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    if (_needCountry) {
      _loading = false;
    } else {
      _load();
    }
    _countUnread();
  }

  void _chosen(String country) {
    setState(() => _needCountry = false);
    _load();
  }

  @override
  void dispose() {
    _q.dispose();
    super.dispose();
  }

  Future<void> _load({bool next = false}) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final q = _q.text.trim();
    try {
      final answer = await _api.send('GET', '/v1/listings', query: {
        if (q.isNotEmpty) 'q': q,
        if (_kind != null) 'kind': _kind!,
        'offset': '${next ? _listings.length : 0}',
        'limit': '$page',
      });
      final found = [
        for (final row in (answer! as List<dynamic>).cast<Map<String, dynamic>>()) ListingOut.fromJson(row),
      ];
      if (!mounted) return;
      setState(() {
        _listings = next ? [..._listings, ...found] : found;
        _more = found.length == page;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      if (error.code == countryNeeded) {
        setState(() => _needCountry = true);
      } else {
        setState(() => _error = error.offline ? s.needsConnection : error.status == 404 ? s.market('closed') : s.unexpected);
      }
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _push(Widget screen) async {
    await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => screen));
    if (!mounted) return;
    await _load();
    await _countUnread();
  }

  /// Unread messages, for the link to the conversations. A failure leaves the plain link.
  Future<void> _countUnread() async {
    try {
      final answer = await _api.send('GET', '/v1/conversations/unread');
      final unread = (answer! as Map<String, dynamic>)['unread'];
      if (mounted && unread is int) setState(() => _unread = unread);
    } on ApiError {
      // The link stays without a count.
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(s.market('title')),
        actions: [
          if (widget.reviewer)
            IconButton(
              key: const Key('market-reports'),
              tooltip: s.market('reports'),
              onPressed: () => _push(ReportsScreen(services: widget.services)),
              icon: const Icon(Icons.flag_outlined),
            ),
          if (widget.reviewer)
            IconButton(
              key: const Key('market-review'),
              tooltip: s.market('review'),
              onPressed: () => _push(ReviewScreen(services: widget.services)),
              icon: const Icon(Icons.fact_check_outlined),
            ),
          IconButton(
            key: const Key('my-listings'),
            tooltip: s.market('mine'),
            onPressed: () => _push(MyListingsScreen(services: widget.services)),
            icon: const Icon(Icons.sell_outlined),
          ),
        ],
      ),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.market('caption'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.xs),
            Text(s.market('intro')),
            const SizedBox(height: DolabSpace.m),
            if (_needCountry) CountryChooser(api: _api, onChosen: _chosen) else ..._market(s),
          ],
        ),
      ),
    );
  }

  List<Widget> _market(Strings s) => [
            Wrap(
              spacing: DolabSpace.s,
              runSpacing: DolabSpace.s,
              children: [
                OutlinedButton(
                  key: const Key('market-messages'),
                  style: marketOutlined,
                  onPressed: () => _push(ConversationsScreen(services: widget.services)),
                  child: Text(_unread > 0 ? s.marketMessagesCount(_unread) : s.market('messages')),
                ),
                OutlinedButton(
                  key: const Key('market-orders'),
                  style: marketOutlined,
                  onPressed: () => _push(OrdersScreen(services: widget.services)),
                  child: Text(s.market('orders')),
                ),
              ],
            ),
            const SizedBox(height: DolabSpace.m),
            TextField(
              key: const Key('market-q'),
              controller: _q,
              maxLength: 80,
              textInputAction: TextInputAction.search,
              onSubmitted: (_) => _load(),
              decoration: InputDecoration(labelText: s.market('q'), counterText: ''),
            ),
            const SizedBox(height: DolabSpace.s),
            Text(s.market('kindLabel'), style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: DolabSpace.s),
            Wrap(
              spacing: DolabSpace.s,
              runSpacing: DolabSpace.s,
              children: [
                _chip(null, s.market('any')),
                for (final k in listingKinds) _chip(k, s.marketKind(k)),
              ],
            ),
            const SizedBox(height: DolabSpace.s),
            FilledButton(key: const Key('market-find'), onPressed: _loading ? null : _load, child: Text(s.market('find'))),
            const SizedBox(height: DolabSpace.m),
            if (_error != null) MarketNote(_error!, key: const Key('market-error')),
            if (_loading && _listings.isEmpty)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (!_loading && _error == null && _listings.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: DolabSpace.l),
                child: Text(s.market('none'), key: const Key('market-none'), textAlign: TextAlign.center),
              ),
            for (final listing in _listings)
              ListingTile(
                key: Key('listing-${listing.id}'),
                listing: listing,
                baseUrl: _api.baseUrl,
                onOpen: () => _push(ListingScreen(services: widget.services, listingId: listing.id)),
              ),
            if (_more)
              OutlinedButton(
                key: const Key('market-more'),
                style: marketOutlined,
                onPressed: _loading ? null : () => _load(next: true),
                child: Text(s.market('more')),
              ),
          ];

  Widget _chip(String? kind, String label) {
    final selected = kind == _kind;
    return ChoiceChip(
      key: Key('market-kind-${kind ?? 'any'}'),
      label: Text(label),
      selected: selected,
      showCheckmark: false,
      selectedColor: DolabColors.primary,
      labelStyle: TextStyle(color: selected ? DolabColors.background : DolabColors.textMain),
      shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
      onSelected: (_) {
        setState(() => _kind = kind);
        _load();
      },
    );
  }
}
