import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'listing_buyer.dart';
import 'market.dart';
import 'market_widgets.dart';
import 'orders_screen.dart';

/// One listing (phase 4, parts 4c and 4d): its photos and details. On the seller's own listing, the
/// step it is at, why it was rejected, "Confirm and publish" / "Withdraw the listing", and its
/// orders once published. On someone else's, the seller's rating and what a buyer can do.
class ListingScreen extends StatefulWidget {
  const ListingScreen({super.key, required this.services, required this.listingId, this.message});

  final Services services;
  final String listingId;

  /// Shown when the screen opens, e.g. "The listing is sent for review."
  final String? message;

  @override
  State<ListingScreen> createState() => _ListingScreenState();
}

class _ListingScreenState extends State<ListingScreen> {
  ListingOut? _listing;
  bool _loading = true;
  bool _busy = false;
  bool _missing = false;
  String? _message;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _message = widget.message;
    _load();
  }

  Future<void> _load() async {
    try {
      final answer = await _api.send('GET', '/v1/listings/${Uri.encodeComponent(widget.listingId)}');
      if (!mounted) return;
      setState(() {
        _listing = ListingOut.fromJson(answer! as Map<String, dynamic>);
        _missing = false;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() {
        if (error.status == 404) {
          _missing = true;
        } else {
          _message = error.offline ? s.needsConnection : s.unexpected;
        }
      });
    }
    if (mounted) setState(() => _loading = false);
  }

  /// Confirm or withdraw, then show what happened. The item's status changes on the server, so
  /// the device's copy is brought up to date.
  Future<void> _act(String action, String done) async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    String message;
    try {
      final answer = await _api.send('POST', '/v1/listings/${Uri.encodeComponent(widget.listingId)}/$action');
      _listing = ListingOut.fromJson(answer! as Map<String, dynamic>);
      message = done;
      try {
        await widget.services.syncer.pull();
      } on ApiError {
        // The wardrobe catches up at its next sync.
      }
    } on ApiError catch (error) {
      message = error.offline ? s.needsConnection : s.conflict;
      if (!error.offline) await _load();
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
  }

  Future<void> _withdraw() async {
    final s = Strings.of(context);
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(s.market('withdrawTitle')),
        content: Text(s.market('withdrawBody')),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: Text(s.cancel)),
          FilledButton(
            key: const Key('withdraw-sure'),
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(s.market('withdraw')),
          ),
        ],
      ),
    );
    if (sure == true && mounted) await _act('withdraw', s.market('withdrawn'));
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final listing = _listing;
    return Scaffold(
      appBar: AppBar(title: Text(listing?.title ?? s.market('title'))),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          if (_message != null) MarketNote(_message!, key: const Key('listing-message')),
          if (_loading && listing == null)
            const Padding(
              padding: EdgeInsets.all(DolabSpace.xl),
              child: Center(child: CircularProgressIndicator()),
            ),
          if (_missing) Text(s.market('notFound'), key: const Key('listing-missing')),
          if (listing != null && !_missing) ..._details(listing, s),
        ],
      ),
    );
  }

  List<Widget> _details(ListingOut listing, Strings s) {
    final colour = colourLabel(listing.colour, s);
    final step = listing.mine ? listing.reviewStatus : null;
    return [
      _photos(listing, s),
      const SizedBox(height: DolabSpace.m),
      Text(listing.title, key: const Key('listing-title'), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
      const SizedBox(height: DolabSpace.s),
      Text(priceText(listing), key: const Key('listing-price'), textDirection: TextDirection.ltr,
          style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
      const SizedBox(height: DolabSpace.m),
      _row(s.market('kindLabel'), s.marketKind(listing.kind)),
      _row(s.market('type'), typeLabel(listing.type, s)),
      if (colour != null) _row(s.market('colour'), colour),
      if (listing.size != null) _row(s.market('size'), listing.size!),
      if (listing.description != null) ...[
        const SizedBox(height: DolabSpace.m),
        Text(s.market('description'), style: const TextStyle(fontWeight: FontWeight.w600)),
        const SizedBox(height: DolabSpace.xs),
        Text(listing.description!),
      ],
      const SizedBox(height: DolabSpace.l),
      if (step != null) ...[
        _row(s.market('stepLabel'), s.marketStep(step)),
        if (step == 'rejected' && listing.rejectReason != null)
          Padding(
            padding: const EdgeInsets.only(top: DolabSpace.xs),
            child: Text(s.marketReason(rejectText(listing.rejectReason, s)), key: const Key('listing-reason')),
          ),
        if (step == 'auto_checked' && listing.autoFlagged == true)
          Padding(
            padding: const EdgeInsets.only(top: DolabSpace.xs),
            child: Text(s.market('flaggedForSeller'), key: const Key('listing-flag'),
                style: const TextStyle(color: DolabColors.textSecondary)),
          ),
        const SizedBox(height: DolabSpace.m),
        if (canConfirm(listing))
          FilledButton(
            key: const Key('listing-confirm'),
            onPressed: _busy ? null : () => _act('confirm', s.market('confirmed')),
            child: Text(s.market('confirm')),
          ),
        if (canWithdraw(listing)) ...[
          const SizedBox(height: DolabSpace.s),
          OutlinedButton(
            key: const Key('listing-withdraw'),
            style: marketOutlined,
            onPressed: _busy ? null : _withdraw,
            child: Text(s.market('withdraw')),
          ),
        ],
        if (visibleSteps.contains(step)) ...[
          const SizedBox(height: DolabSpace.s),
          OutlinedButton(
            key: const Key('listing-orders'),
            style: marketOutlined,
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => OrdersScreen(services: widget.services, role: 'seller'))),
            child: Text(s.market('orders')),
          ),
        ],
      ] else ...[
        Text(ratingText(listing, s) ?? s.market('noRatings'), key: const Key('listing-rating'),
            style: const TextStyle(color: DolabColors.textSecondary)),
        const SizedBox(height: DolabSpace.m),
        ListingBuyerPanel(services: widget.services, listing: listing, onChanged: _load),
      ],
    ];
  }

  Widget _photos(ListingOut listing, Strings s) {
    if (listing.photos.isEmpty) {
      return Container(
        key: const Key('listing-no-photo'),
        height: 200,
        alignment: Alignment.center,
        decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
        child: Text(s.noPhoto, style: const TextStyle(color: DolabColors.textSecondary)),
      );
    }
    return SizedBox(
      height: 240,
      child: ListView(
        scrollDirection: Axis.horizontal,
        children: [
          for (final photo in listing.photos)
            Padding(
              padding: const EdgeInsetsDirectional.only(end: DolabSpace.s),
              child: Image.network(_api.baseUrl.resolve(photo.url).toString(), height: 240, fit: BoxFit.cover,
                  semanticLabel: listing.title,
                  errorBuilder: (context, error, stack) => const SizedBox(width: 160, height: 240)),
            ),
        ],
      ),
    );
  }

  Widget _row(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: DolabSpace.xs),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 120, child: Text(label, style: const TextStyle(color: DolabColors.textSecondary))),
          Expanded(child: Text(value)),
        ],
      ),
    );
  }
}
