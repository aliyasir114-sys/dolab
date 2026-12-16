import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'countries.dart';
import 'country_chooser.dart';
import 'listing_screen.dart';
import 'market.dart';
import 'market_widgets.dart';

/// Put a wardrobe item up for sale (phase 4, part 4c; PRD M5). The server checks it at once; a
/// reviewer then checks the content, and the seller confirms it to publish it.
class SellScreen extends StatefulWidget {
  const SellScreen({super.key, required this.services, required this.item, this.country});

  final Services services;
  final ItemOut item;

  /// The seller's country (phase 4e): asked for first when not chosen yet, and its usual currency
  /// fills in an empty price currency.
  final String? country;

  @override
  State<SellScreen> createState() => _SellScreenState();
}

class _SellScreenState extends State<SellScreen> {
  late final _title = TextEditingController(
      text: widget.item.name.length > titleMax ? widget.item.name.substring(0, titleMax) : widget.item.name);
  final _price = TextEditingController();
  late final _currency = TextEditingController(text: widget.item.currency ?? currencyOf(widget.country));
  final _size = TextEditingController();
  final _description = TextEditingController();
  String _kind = 'used';
  Map<String, String> _errors = const {};
  String? _message;
  bool _busy = false;
  late bool _needCountry = widget.country == null;

  ApiClient get _api => widget.services.api;

  @override
  void dispose() {
    for (final c in [_title, _price, _currency, _size, _description]) {
      c.dispose();
    }
    super.dispose();
  }

  ListingForm get _form => ListingForm(
        title: _title.text,
        description: _description.text,
        price: _price.text,
        currency: _currency.text,
        size: _size.text,
        kind: _kind,
      );

  Future<void> _send() async {
    final s = Strings.of(context);
    final form = _form;
    final errors = validateListing(form, s);
    setState(() {
      _errors = errors;
      _message = null;
    });
    if (errors.isNotEmpty) return;
    setState(() => _busy = true);
    String? message;
    ListingOut? listing;
    try {
      final answer = await _api.send('POST', '/v1/listings', json: listingBody(widget.item.id, form));
      listing = ListingOut.fromJson(answer! as Map<String, dynamic>);
      if (listing.reviewStatus == 'rejected') {
        final reason = rejectText(listing.rejectReason, s);
        message = listing.rejectReason?.contains('quick-pick') == true ? reason : s.marketRejectedNow(reason);
        listing = null;
      } else {
        // The item is for sale now: bring the device's copy up to date.
        try {
          await widget.services.syncer.pull();
        } on ApiError {
          // The wardrobe catches up at its next sync.
        }
      }
    } on ApiError catch (error) {
      if (error.code == countryNeeded) {
        if (mounted) {
          setState(() {
            _busy = false;
            _needCountry = true;
          });
        }
        return;
      }
      message = error.offline
          ? s.needsConnection
          : error.status == 409
              ? s.market('cannotSell')
              : error.status == 404
                  ? s.itemGone
                  : s.unexpected;
    }
    if (!mounted) return;
    if (listing != null) {
      await Navigator.of(context).pushReplacement(MaterialPageRoute<void>(
        builder: (_) => ListingScreen(services: widget.services, listingId: listing!.id, message: s.market('sent')),
      ));
      return;
    }
    setState(() {
      _busy = false;
      _message = message;
    });
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final item = widget.item;
    return Scaffold(
      appBar: AppBar(title: Text(s.market('sellTitle'))),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          Text(s.market('sellIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
          const SizedBox(height: DolabSpace.m),
          if (_message != null) MarketNote(_message!, key: const Key('sell-message')),
          if (!canSell(item.status))
            Text(item.status == 'for_sale' ? s.market('onSale') : s.market('cannotSell'), key: const Key('sell-locked'))
          else if (_needCountry)
            CountryChooser(
              api: _api,
              onChosen: (country) => setState(() {
                _needCountry = false;
                if (_currency.text.trim().isEmpty) _currency.text = currencyOf(country);
              }),
            )
          else ...[
            Text(s.marketItem(item.name)),
            const SizedBox(height: DolabSpace.m),
            _field('title', _title, s.market('listingTitle'), max: titleMax),
            _field('price', _price, s.market('price'),
                type: const TextInputType.numberWithOptions(decimal: true), direction: TextDirection.ltr),
            _field('currency', _currency, s.market('currency'),
                hint: s.market('currencyHint'), max: 3, direction: TextDirection.ltr),
            _field('size', _size, '${s.market('size')} ${s.optional}', max: sizeMax),
            Text(s.market('kindLabel'), style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: DolabSpace.s),
            Wrap(
              spacing: DolabSpace.s,
              runSpacing: DolabSpace.s,
              children: [for (final k in listingKinds) _chip(k, s)],
            ),
            const SizedBox(height: DolabSpace.m),
            _field('description', _description, '${s.market('description')} ${s.optional}',
                max: descriptionMax, lines: 4),
            const SizedBox(height: DolabSpace.s),
            FilledButton(key: const Key('sell-send'), onPressed: _busy ? null : _send, child: Text(s.market('send'))),
          ],
        ],
      ),
    );
  }

  Widget _field(String name, TextEditingController controller, String label,
      {String? hint, int? max, int lines = 1, TextInputType? type, TextDirection? direction}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: DolabSpace.m),
      child: TextField(
        key: Key('sell-$name'),
        controller: controller,
        maxLength: max,
        minLines: lines,
        maxLines: lines,
        keyboardType: type,
        textDirection: direction,
        decoration: InputDecoration(labelText: label, helperText: hint, errorText: _errors[name], counterText: ''),
      ),
    );
  }

  Widget _chip(String kind, Strings s) {
    final selected = kind == _kind;
    return ChoiceChip(
      key: Key('sell-kind-$kind'),
      label: Text(s.marketKind(kind)),
      selected: selected,
      showCheckmark: false,
      selectedColor: DolabColors.primary,
      labelStyle: TextStyle(color: selected ? DolabColors.background : DolabColors.textMain),
      shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
      onSelected: _busy ? null : (_) => setState(() => _kind = kind),
    );
  }
}
