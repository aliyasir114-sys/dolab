import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'listing_screen.dart';
import 'market_widgets.dart';

/// The seller's own listings at every step, newest first (phase 4, part 4c).
class MyListingsScreen extends StatefulWidget {
  const MyListingsScreen({super.key, required this.services});

  final Services services;

  @override
  State<MyListingsScreen> createState() => _MyListingsScreenState();
}

class _MyListingsScreenState extends State<MyListingsScreen> {
  List<ListingOut>? _listings;
  String? _error;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final answer = await _api.send('GET', '/v1/listings/mine');
      if (!mounted) return;
      setState(() {
        _listings = [for (final row in (answer! as List<dynamic>).cast<Map<String, dynamic>>()) ListingOut.fromJson(row)];
        _error = null;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() => _error = error.offline ? s.needsConnection : error.status == 404 ? s.market('closed') : s.unexpected);
    }
  }

  Future<void> _open(ListingOut listing) async {
    await Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => ListingScreen(services: widget.services, listingId: listing.id),
    ));
    if (mounted) await _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final listings = _listings;
    return Scaffold(
      appBar: AppBar(title: Text(s.market('mine'))),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.market('mineIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            if (_error != null) MarketNote(_error!, key: const Key('mine-error')),
            if (listings == null && _error == null)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (listings != null && listings.isEmpty)
              Text(s.market('mineNone'), key: const Key('mine-none'), textAlign: TextAlign.center),
            if (listings != null)
              for (final listing in listings)
                ListingTile(
                  key: Key('listing-${listing.id}'),
                  listing: listing,
                  baseUrl: _api.baseUrl,
                  onOpen: () => _open(listing),
                ),
          ],
        ),
      ),
    );
  }
}
