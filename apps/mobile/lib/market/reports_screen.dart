import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'market.dart';
import 'market_widgets.dart';

/// Reports on published listings, for the market's reviewers (phase 4d, PRD M7, X1): oldest
/// first, with nothing about who reported. Keep the listing, or remove it with a reason its
/// seller sees.
class ReportsScreen extends StatefulWidget {
  const ReportsScreen({super.key, required this.services});

  final Services services;

  @override
  State<ReportsScreen> createState() => _ReportsScreenState();
}

class _ReportsScreenState extends State<ReportsScreen> {
  List<ReportReviewOut>? _queue;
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
      final answer = await _api.send('GET', '/v1/admin/reports');
      if (!mounted) return;
      setState(() {
        _queue = [
          for (final row in (answer! as List<dynamic>).cast<Map<String, dynamic>>()) ReportReviewOut.fromJson(row),
        ];
        _error = null;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() => _error = error.status == 403
          ? s.market('reviewOnly')
          : error.status == 404
              ? s.market('closed')
              : marketErrorText(error, s));
    }
  }

  TextEditingController _reason(String id) => _reasons.putIfAbsent(id, TextEditingController.new);

  Future<void> _decide(ReportReviewOut report, {required bool remove}) async {
    final s = Strings.of(context);
    final reason = _reason(report.id).text.trim();
    if (remove && reason.isEmpty) {
      setState(() => _reasonErrors[report.id] = s.market('removeReasonNeeded'));
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
      _reasonErrors.remove(report.id);
    });
    String message;
    try {
      await _api.send('POST', '/v1/admin/reports/${Uri.encodeComponent(report.id)}',
          json: ReportDecisionIn(result: remove ? 'remove' : 'dismiss', reason: remove ? reason : null).toJson());
      message = remove ? s.market('removed') : s.market('dismissed');
      _reasons.remove(report.id)?.dispose();
    } on ApiError catch (error) {
      message = error.status == 409 || error.status == 404
          ? s.market('alreadyDecided')
          : error.status == 403
              ? s.market('reviewOnly')
              : marketErrorText(error, s);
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
      appBar: AppBar(title: Text(s.market('reports'))),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.market('reportsIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            if (_message != null) MarketNote(_message!, key: const Key('reports-message')),
            if (_error != null) MarketNote(_error!, key: const Key('reports-error')),
            if (queue == null && _error == null)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (queue != null && queue.isEmpty)
              Text(s.market('reportsNone'), key: const Key('reports-none'), textAlign: TextAlign.center),
            if (queue != null)
              for (final report in queue) _card(report, s),
          ],
        ),
      ),
    );
  }

  Widget _card(ReportReviewOut report, Strings s) {
    final listing = report.listing;
    return Container(
      key: Key('report-${report.id}'),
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
                    if (listing.description != null) ...[
                      const SizedBox(height: DolabSpace.xs),
                      Text(listing.description!, style: const TextStyle(color: DolabColors.textSecondary)),
                    ],
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: DolabSpace.m),
          Text(s.marketReportOf(s.market('reasonOption.${report.reason}')), style: const TextStyle(fontWeight: FontWeight.w600)),
          if (report.details != null) ...[
            const SizedBox(height: DolabSpace.xs),
            Text(report.details!),
          ],
          const SizedBox(height: DolabSpace.m),
          TextField(
            key: Key('report-${report.id}-reason'),
            controller: _reason(report.id),
            maxLength: reasonMax,
            decoration: InputDecoration(
              labelText: s.market('removeReason'),
              helperText: s.market('removeReasonHint'),
              errorText: _reasonErrors[report.id],
              counterText: '',
            ),
          ),
          const SizedBox(height: DolabSpace.s),
          Wrap(
            spacing: DolabSpace.s,
            runSpacing: DolabSpace.s,
            children: [
              OutlinedButton(
                key: Key('report-${report.id}-dismiss'),
                style: marketOutlined,
                onPressed: _busy ? null : () => _decide(report, remove: false),
                child: Text(s.market('dismiss')),
              ),
              FilledButton(
                key: Key('report-${report.id}-remove'),
                onPressed: _busy ? null : () => _decide(report, remove: true),
                child: Text(s.market('remove')),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
