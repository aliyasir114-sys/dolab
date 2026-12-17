import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'market.dart';
import 'market_widgets.dart';

/// The content review, for the market's reviewers only (phase 4, part 4c; PRD M3 step 3, X1):
/// listings that passed the automatic check, oldest first, to approve or reject with a reason
/// the seller sees.
class ReviewScreen extends StatefulWidget {
  const ReviewScreen({super.key, required this.services});

  final Services services;

  @override
  State<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends State<ReviewScreen> {
  List<ListingOut>? _queue;
  final Map<String, TextEditingController> _reasons = {};
  final Map<String, String> _reasonErrors = {};
  String? _error;
  String? _message;
  bool _busy = false;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    for (final c in _reasons.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final answer = await _api.send('GET', '/v1/admin/reviews');
      if (!mounted) return;
      setState(() {
        _queue = [for (final row in (answer! as List<dynamic>).cast<Map<String, dynamic>>()) ListingOut.fromJson(row)];
        _error = null;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() => _error = error.offline
          ? s.needsConnection
          : error.status == 403
              ? s.market('reviewOnly')
              : error.status == 404
                  ? s.market('closed')
                  : s.unexpected);
    }
  }

  TextEditingController _reason(String id) => _reasons.putIfAbsent(id, TextEditingController.new);

  Future<void> _review(ListingOut listing, {required bool approve}) async {
    final s = Strings.of(context);
    final reason = _reason(listing.id).text.trim();
    if (!approve && reason.isEmpty) {
      setState(() => _reasonErrors[listing.id] = s.market('rejectReasonNeeded'));
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
      _reasonErrors.remove(listing.id);
    });
    String message;
    try {
      await _api.send('POST', '/v1/admin/reviews/${Uri.encodeComponent(listing.id)}',
          json: ReviewIn(result: approve ? 'approve' : 'reject', reason: approve ? null : reason).toJson());
      message = approve ? s.market('approved') : s.market('rejected');
      _reasons.remove(listing.id)?.dispose();
    } on ApiError catch (error) {
      message = error.offline
          ? s.needsConnection
          : error.status == 409 || error.status == 404
              ? s.market('alreadyReviewed')
              : error.status == 403
                  ? s.market('reviewOnly')
                  : s.unexpected;
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
    await _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final queue = _queue;
    return Scaffold(
      appBar: AppBar(title: Text(s.market('review'))),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          key: const Key('review-list'),
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.market('reviewIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            if (_message != null) MarketNote(_message!, key: const Key('review-message')),
            if (_error != null) MarketNote(_error!, key: const Key('review-error')),
            if (queue == null && _error == null)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (queue != null && queue.isEmpty)
              Text(s.market('reviewNone'), key: const Key('review-none'), textAlign: TextAlign.center),
            if (queue != null) for (final listing in queue) _card(listing, s),
          ],
        ),
      ),
    );
  }

  Widget _card(ListingOut listing, Strings s) {
    final colour = colourLabel(listing.colour, s);
    final details = [
      s.marketKind(listing.kind),
      typeLabel(listing.type, s),
      if (colour != null) colour,
      if (listing.size != null) listing.size!,
    ];
    return Container(
      key: Key('review-${listing.id}'),
      margin: const EdgeInsets.only(bottom: DolabSpace.m),
      padding: const EdgeInsets.all(DolabSpace.m),
      decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ListingThumb(listing: listing, baseUrl: _api.baseUrl),
              const SizedBox(width: DolabSpace.m),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(listing.title, style: const TextStyle(fontWeight: FontWeight.w700)),
                    const SizedBox(height: DolabSpace.xs),
                    Text(priceText(listing), textDirection: TextDirection.ltr),
                    const SizedBox(height: DolabSpace.xs),
                    Text(details.join(' · '), style: const TextStyle(color: DolabColors.textSecondary)),
                  ],
                ),
              ),
            ],
          ),
          if (reviewFlag(listing, s) case final flag?) ...[
            const SizedBox(height: DolabSpace.s),
            Container(
              key: Key('review-${listing.id}-flag'),
              padding: const EdgeInsets.all(DolabSpace.s),
              decoration: BoxDecoration(border: Border.all(color: DolabColors.textMain)),
              child: Text(flag, style: const TextStyle(fontWeight: FontWeight.w600)),
            ),
          ],
          if (listing.description != null) ...[
            const SizedBox(height: DolabSpace.s),
            Text(listing.description!),
          ],
          const SizedBox(height: DolabSpace.m),
          TextField(
            key: Key('review-${listing.id}-reason'),
            controller: _reason(listing.id),
            maxLength: reasonMax,
            decoration: InputDecoration(
              labelText: s.market('rejectReason'),
              helperText: s.market('rejectReasonHint'),
              errorText: _reasonErrors[listing.id],
              counterText: '',
            ),
          ),
          const SizedBox(height: DolabSpace.s),
          Wrap(
            spacing: DolabSpace.s,
            runSpacing: DolabSpace.s,
            children: [
              FilledButton(
                key: Key('review-${listing.id}-approve'),
                onPressed: _busy ? null : () => _review(listing, approve: true),
                child: Text(s.market('approve')),
              ),
              OutlinedButton(
                key: Key('review-${listing.id}-reject'),
                style: marketOutlined,
                onPressed: _busy ? null : () => _review(listing, approve: false),
                child: Text(s.market('reject')),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
