import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'conversation_screen.dart' show shortMoment;
import 'listing_screen.dart';
import 'market.dart';
import 'market_widgets.dart';

/// The person's orders (phase 4d, PRD M6, M7): what they ask to buy and what others ask to buy
/// from them. The seller accepts, declines or completes; either side cancels; the buyer rates the
/// seller after the sale. Payment and handover are agreed between them, outside the app.
class OrdersScreen extends StatefulWidget {
  const OrdersScreen({super.key, required this.services, this.role = 'buyer'});

  final Services services;

  /// The side shown first: buyer or seller.
  final String role;

  @override
  State<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends State<OrdersScreen> {
  static const page = 50;

  late String _role = widget.role;
  List<OrderOut>? _orders;
  bool _more = false;
  bool _busy = false;
  String? _error;
  String? _message;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load({bool next = false}) async {
    try {
      final answer = await _api.send('GET', '/v1/orders', query: {
        'role': _role,
        'offset': '${next ? (_orders?.length ?? 0) : 0}',
        'limit': '$page',
      });
      final found = [for (final row in (answer! as List<dynamic>).cast<Map<String, dynamic>>()) OrderOut.fromJson(row)];
      if (!mounted) return;
      setState(() {
        _orders = next ? [...?_orders, ...found] : found;
        _more = found.length == page;
        _error = null;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() => _error = error.status == 404 ? s.market('closed') : marketErrorText(error, s));
    }
  }

  void _replace(OrderOut order) {
    setState(() => _orders = [for (final o in _orders ?? const <OrderOut>[]) o.id == order.id ? order : o]);
  }

  Future<void> _act(OrderOut order, String action) async {
    final s = Strings.of(context);
    if (action == 'complete' && !await _sure(s)) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    String message;
    try {
      final answer = await _api.send('POST', '/v1/orders/${Uri.encodeComponent(order.id)}/$action');
      _replace(OrderOut.fromJson(answer! as Map<String, dynamic>));
      message = s.market('actionDone.$action');
      // Accepting or completing one order changes the others on the same listing.
      if (action == 'accept' || action == 'complete') await _load();
      if (action == 'complete') {
        try {
          await widget.services.syncer.pull();
        } on ApiError {
          // The wardrobe shows the item as sold at its next sync.
        }
      }
    } on ApiError catch (error) {
      if (error.status == 409 || error.status == 404) {
        message = s.market('orderChanged');
        await _load();
      } else {
        message = marketErrorText(error, s);
      }
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
  }

  Future<bool> _sure(Strings s) async {
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(s.market('completeTitle')),
        content: Text(s.market('completeBody')),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: Text(s.cancel)),
          FilledButton(
            key: const Key('complete-sure'),
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(s.market('action.complete')),
          ),
        ],
      ),
    );
    return sure == true && mounted;
  }

  void _pick(String role) {
    if (role == _role) return;
    setState(() {
      _role = role;
      _orders = null;
      _message = null;
    });
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final orders = _orders;
    return Scaffold(
      appBar: AppBar(title: Text(s.market('orders'))),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.market('ordersIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.xs),
            Text(s.market('outside'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            Wrap(
              spacing: DolabSpace.s,
              children: [
                marketChip(key: const Key('orders-buyer'), label: s.market('buying'), selected: _role == 'buyer',
                    onSelected: () => _pick('buyer')),
                marketChip(key: const Key('orders-seller'), label: s.market('selling'), selected: _role == 'seller',
                    onSelected: () => _pick('seller')),
              ],
            ),
            const SizedBox(height: DolabSpace.m),
            if (_message != null) MarketNote(_message!, key: const Key('orders-message')),
            if (_error != null) MarketNote(_error!, key: const Key('orders-error')),
            if (orders == null && _error == null)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (orders != null && orders.isEmpty)
              Text(s.market('ordersNone'), key: const Key('orders-none'), textAlign: TextAlign.center),
            if (orders != null)
              for (final order in orders) _card(order, s),
            if (_more)
              OutlinedButton(
                key: const Key('orders-more'),
                style: marketOutlined,
                onPressed: () => _load(next: true),
                child: Text(s.market('more')),
              ),
          ],
        ),
      ),
    );
  }

  Widget _card(OrderOut order, Strings s) {
    final listingId = order.listingId;
    final ended = order.status == 'declined' || order.status == 'cancelled';
    return Container(
      key: Key('order-${order.id}'),
      margin: const EdgeInsets.only(bottom: DolabSpace.m),
      padding: const EdgeInsets.all(DolabSpace.m),
      decoration: BoxDecoration(border: Border.all(color: ended ? DolabColors.border : DolabColors.primary)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: listingId == null
                    ? Text(order.title, style: const TextStyle(fontWeight: FontWeight.w700))
                    : InkWell(
                        key: Key('order-${order.id}-listing'),
                        onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                            builder: (_) => ListingScreen(services: widget.services, listingId: listingId))),
                        child: Text(order.title,
                            style: const TextStyle(fontWeight: FontWeight.w700, decoration: TextDecoration.underline)),
                      ),
              ),
              const SizedBox(width: DolabSpace.s),
              Text(orderPriceText(order), textDirection: TextDirection.ltr, style: const TextStyle(fontWeight: FontWeight.w700)),
            ],
          ),
          const SizedBox(height: DolabSpace.xs),
          Text(orderStateText(order, s), key: Key('order-${order.id}-state'), style: const TextStyle(fontWeight: FontWeight.w600)),
          if (order.note != null) ...[
            const SizedBox(height: DolabSpace.xs),
            Text(s.marketOrderNote(order.note!)),
          ],
          const SizedBox(height: DolabSpace.xs),
          Text(shortMoment(order.createdAt), textDirection: TextDirection.ltr,
              style: const TextStyle(color: DolabColors.textSecondary, fontSize: 12)),
          if (orderActions(order).isNotEmpty) ...[
            const SizedBox(height: DolabSpace.s),
            Wrap(
              spacing: DolabSpace.s,
              runSpacing: DolabSpace.s,
              children: [
                for (final action in orderActions(order))
                  if (action == 'accept' || action == 'complete')
                    FilledButton(
                      key: Key('order-${order.id}-$action'),
                      onPressed: _busy ? null : () => _act(order, action),
                      child: Text(s.market('action.$action')),
                    )
                  else
                    OutlinedButton(
                      key: Key('order-${order.id}-$action'),
                      style: marketOutlined,
                      onPressed: _busy ? null : () => _act(order, action),
                      child: Text(s.market('action.$action')),
                    ),
              ],
            ),
          ],
          if (canRate(order)) RatingForm(key: Key('order-${order.id}-rating'), services: widget.services, order: order, onSaved: _replace),
        ],
      ),
    );
  }
}

/// The buyer's rating of the seller after a completed order: 1 to 5 stars and an optional comment.
class RatingForm extends StatefulWidget {
  const RatingForm({super.key, required this.services, required this.order, required this.onSaved});

  final Services services;
  final OrderOut order;
  final void Function(OrderOut order) onSaved;

  @override
  State<RatingForm> createState() => _RatingFormState();
}

class _RatingFormState extends State<RatingForm> {
  late int? _stars = widget.order.rating?.stars;
  late final _comment = TextEditingController(text: widget.order.rating?.comment ?? '');
  String? _starsError;
  String? _message;
  bool _busy = false;

  String get _path => '/v1/orders/${Uri.encodeComponent(widget.order.id)}/rating';

  @override
  void dispose() {
    _comment.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final s = Strings.of(context);
    final stars = _stars;
    if (stars == null) {
      setState(() => _starsError = s.market('starsNeeded'));
      return;
    }
    setState(() {
      _busy = true;
      _starsError = null;
      _message = null;
    });
    final comment = _comment.text.trim();
    String message;
    try {
      final answer = await widget.services.api
          .send('PUT', _path, json: RatingIn(stars: stars, comment: comment.isEmpty ? null : comment).toJson());
      widget.onSaved(OrderOut.fromJson(answer! as Map<String, dynamic>));
      message = s.market('ratingSaved');
    } on ApiError catch (error) {
      message = marketErrorText(error, s);
    }
    if (mounted) {
      setState(() {
        _busy = false;
        _message = message;
      });
    }
  }

  Future<void> _remove() async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    String message;
    try {
      await widget.services.api.send('DELETE', _path);
      final o = widget.order;
      widget.onSaved(OrderOut(
        cancelledBy: o.cancelledBy, createdAt: o.createdAt, currency: o.currency, id: o.id, listingId: o.listingId,
        note: o.note, price: o.price, role: o.role, status: o.status, title: o.title, updatedAt: o.updatedAt,
      ));
      _stars = null;
      _comment.clear();
      message = s.market('ratingRemoved');
    } on ApiError catch (error) {
      message = marketErrorText(error, s);
    }
    if (mounted) {
      setState(() {
        _busy = false;
        _message = message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final id = widget.order.id;
    final rating = widget.order.rating;
    return Padding(
      padding: const EdgeInsets.only(top: DolabSpace.m),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Divider(color: DolabColors.border),
          Text(s.market('rate'), style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
          if (rating != null) Text(s.marketYourRating(rating.stars), key: Key('order-$id-your-rating')),
          if (_message != null) ...[
            const SizedBox(height: DolabSpace.s),
            MarketNote(_message!, key: Key('order-$id-rating-message')),
          ],
          const SizedBox(height: DolabSpace.s),
          Text(s.market('stars'), style: const TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: DolabSpace.s),
          Wrap(
            spacing: DolabSpace.s,
            runSpacing: DolabSpace.s,
            children: [
              for (var n = 1; n <= 5; n++)
                marketChip(
                  key: Key('order-$id-stars-$n'),
                  label: s.marketStarsOf(n),
                  selected: _stars == n,
                  onSelected: () => setState(() => _stars = n),
                ),
            ],
          ),
          if (_starsError != null)
            Padding(
              padding: const EdgeInsets.only(top: DolabSpace.xs),
              child: Text(_starsError!, key: Key('order-$id-stars-error'), style: const TextStyle(fontWeight: FontWeight.w600)),
            ),
          TextField(
            key: Key('order-$id-comment'),
            controller: _comment,
            maxLength: commentMax,
            maxLines: 3,
            minLines: 1,
            decoration: InputDecoration(
              labelText: s.market('comment'),
              helperText: s.market('commentHint'),
              helperMaxLines: 2,
              counterText: '',
            ),
          ),
          const SizedBox(height: DolabSpace.s),
          Wrap(
            spacing: DolabSpace.s,
            runSpacing: DolabSpace.s,
            children: [
              FilledButton(key: Key('order-$id-rate'), onPressed: _busy ? null : _save, child: Text(s.market('saveRating'))),
              if (rating != null)
                OutlinedButton(
                  key: Key('order-$id-unrate'),
                  style: marketOutlined,
                  onPressed: _busy ? null : _remove,
                  child: Text(s.market('removeRating')),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
