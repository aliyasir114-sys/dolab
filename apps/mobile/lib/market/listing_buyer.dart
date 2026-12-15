import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'conversation_screen.dart';
import 'market.dart';
import 'market_widgets.dart';
import 'orders_screen.dart';

/// What a buyer can do on someone else's listing (phase 4d, PRD M6, M7): write to the seller, ask
/// to buy it, and report it. Payment and handover are agreed between them, outside the app.
/// [onChanged] reads the listing again after the server says it changed (reserved, ended).
class ListingBuyerPanel extends StatefulWidget {
  const ListingBuyerPanel({super.key, required this.services, required this.listing, required this.onChanged});

  final Services services;
  final ListingOut listing;
  final Future<void> Function() onChanged;

  @override
  State<ListingBuyerPanel> createState() => _ListingBuyerPanelState();
}

class _ListingBuyerPanelState extends State<ListingBuyerPanel> {
  final _body = TextEditingController();
  final _note = TextEditingController();
  final _details = TextEditingController();
  String? _bodyError;
  String? _writeMessage;
  String? _conversation;
  String? _orderMessage;
  bool _ordered = false;
  String? _reason;
  String? _reasonError;
  String? _reportMessage;
  late bool _reported = widget.listing.reported ?? false;
  bool _busy = false;

  ApiClient get _api => widget.services.api;
  String get _id => widget.listing.id;

  @override
  void dispose() {
    _body.dispose();
    _note.dispose();
    _details.dispose();
    super.dispose();
  }

  Future<void> _write() async {
    final s = Strings.of(context);
    final problem = messageError(_body.text, s);
    setState(() {
      _bodyError = problem;
      _writeMessage = null;
    });
    if (problem != null) return;
    setState(() => _busy = true);
    try {
      final answer = await _api.send('POST', '/v1/conversations',
          json: ConversationStartIn(listingId: _id, body: _body.text.trim()).toJson());
      _conversation = ConversationOut.fromJson(answer! as Map<String, dynamic>).id;
      _body.clear();
      _writeMessage = s.market('messageSent');
    } on ApiError catch (error) {
      _writeMessage = error.status == 404 ? s.market('notFound') : marketErrorText(error, s);
      if (error.status == 404) await widget.onChanged();
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _order() async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _orderMessage = null;
    });
    final note = _note.text.trim();
    try {
      await _api.send('POST', '/v1/orders', json: OrderIn(listingId: _id, note: note.isEmpty ? null : note).toJson());
      _ordered = true;
      _note.clear();
      _orderMessage = s.market('ordered');
    } on ApiError catch (error) {
      if (error.status == 409 && error.code != countryNeeded && error.code != otherCountry) {
        _orderMessage = widget.listing.reserved == true ? s.market('reservedNow') : s.market('alreadyOrdered');
        await widget.onChanged();
      } else {
        _orderMessage = error.status == 404 ? s.market('notFound') : marketErrorText(error, s);
        if (error.status == 404) await widget.onChanged();
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _report() async {
    final s = Strings.of(context);
    final reason = _reason;
    if (reason == null) {
      setState(() => _reasonError = s.market('reasonNeeded'));
      return;
    }
    setState(() {
      _busy = true;
      _reasonError = null;
      _reportMessage = null;
    });
    final details = _details.text.trim();
    try {
      await _api.send('POST', '/v1/listings/${Uri.encodeComponent(_id)}/report',
          json: ReportIn(reason: reason, details: details.isEmpty ? null : details).toJson());
      _reported = true;
      _reportMessage = s.market('reported');
    } on ApiError catch (error) {
      if (error.status == 409) {
        _reported = true;
        _reportMessage = s.market('alreadyReported');
      } else {
        _reportMessage = marketErrorText(error, s);
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _push(Widget screen) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => screen));

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final reserved = widget.listing.reserved == true && !_ordered;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(s.market('outside'), style: const TextStyle(color: DolabColors.textSecondary)),
        const SizedBox(height: DolabSpace.l),
        _heading(s.market('write')),
        if (_writeMessage != null) MarketNote(_writeMessage!, key: const Key('buyer-write-message')),
        TextField(
          key: const Key('buyer-message'),
          controller: _body,
          maxLength: messageMax,
          minLines: 2,
          maxLines: 5,
          decoration: InputDecoration(
            labelText: s.market('message'),
            helperText: s.market('messageHint'),
            helperMaxLines: 2,
            errorText: _bodyError,
            counterText: '',
          ),
        ),
        const SizedBox(height: DolabSpace.s),
        FilledButton(key: const Key('buyer-send'), onPressed: _busy ? null : _write, child: Text(s.market('sendMessage'))),
        if (_conversation != null) ...[
          const SizedBox(height: DolabSpace.s),
          OutlinedButton(
            key: const Key('buyer-open-conversation'),
            style: marketOutlined,
            onPressed: () => _push(ConversationScreen(services: widget.services, conversationId: _conversation!)),
            child: Text(s.market('openConversation')),
          ),
        ],
        const SizedBox(height: DolabSpace.l),
        _heading(s.market('buy')),
        if (_orderMessage != null) MarketNote(_orderMessage!, key: const Key('buyer-order-message')),
        if (reserved)
          Text(s.market('reservedNow'), key: const Key('buyer-reserved'))
        else if (_ordered)
          OutlinedButton(
            key: const Key('buyer-orders'),
            style: marketOutlined,
            onPressed: () => _push(OrdersScreen(services: widget.services)),
            child: Text(s.market('orders')),
          )
        else ...[
          Text(s.market('buyIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
          TextField(
            key: const Key('buyer-note'),
            controller: _note,
            maxLength: noteMax,
            maxLines: 3,
            minLines: 1,
            decoration: InputDecoration(labelText: s.market('note'), counterText: ''),
          ),
          const SizedBox(height: DolabSpace.s),
          FilledButton(key: const Key('buyer-buy'), onPressed: _busy ? null : _order, child: Text(s.market('buy'))),
        ],
        const SizedBox(height: DolabSpace.l),
        Theme(
          data: Theme.of(context).copyWith(dividerColor: DolabColors.border),
          child: ExpansionTile(
            key: const Key('buyer-report'),
            tilePadding: EdgeInsets.zero,
            childrenPadding: const EdgeInsets.only(bottom: DolabSpace.m),
            expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
            iconColor: DolabColors.primary,
            textColor: DolabColors.textMain,
            title: Text(s.market('report'), style: const TextStyle(fontWeight: FontWeight.w600)),
            children: [
              if (_reportMessage != null) MarketNote(_reportMessage!, key: const Key('buyer-report-message')),
              if (_reported && _reportMessage == null) Text(s.market('alreadyReported'), key: const Key('buyer-reported')),
              if (!_reported) ..._reportForm(s),
            ],
          ),
        ),
      ],
    );
  }

  List<Widget> _reportForm(Strings s) {
    return [
      Text(s.market('reportIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
      const SizedBox(height: DolabSpace.s),
      Text(s.market('reportReason'), style: const TextStyle(fontWeight: FontWeight.w600)),
      const SizedBox(height: DolabSpace.s),
      Wrap(
        spacing: DolabSpace.s,
        runSpacing: DolabSpace.s,
        children: [
          for (final reason in reportReasons)
            marketChip(
              key: Key('buyer-reason-$reason'),
              label: s.market('reasonOption.$reason'),
              selected: _reason == reason,
              onSelected: () => setState(() => _reason = reason),
            ),
        ],
      ),
      if (_reasonError != null)
        Padding(
          padding: const EdgeInsets.only(top: DolabSpace.xs),
          child: Text(_reasonError!, key: const Key('buyer-reason-error'), style: const TextStyle(fontWeight: FontWeight.w600)),
        ),
      TextField(
        key: const Key('buyer-details'),
        controller: _details,
        maxLength: detailsMax,
        maxLines: 3,
        minLines: 1,
        decoration: InputDecoration(labelText: s.market('reportDetails'), counterText: ''),
      ),
      const SizedBox(height: DolabSpace.s),
      OutlinedButton(
        key: const Key('buyer-report-send'),
        style: marketOutlined,
        onPressed: _busy ? null : _report,
        child: Text(s.market('reportSend')),
      ),
    ];
  }

  Widget _heading(String text) => Padding(
        padding: const EdgeInsets.only(bottom: DolabSpace.s),
        child: Text(text, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
      );
}
