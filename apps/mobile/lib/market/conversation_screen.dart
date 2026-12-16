import 'dart:async';

import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'listing_screen.dart';
import 'market.dart';
import 'market_widgets.dart';

/// The person's conversations about listings (phase 4d, PRD M6), the latest first. The other side
/// is only «the seller» or «the buyer» (D4-Q5).
class ConversationsScreen extends StatefulWidget {
  const ConversationsScreen({super.key, required this.services});

  final Services services;

  @override
  State<ConversationsScreen> createState() => _ConversationsScreenState();
}

class _ConversationsScreenState extends State<ConversationsScreen> {
  /// The server's page size (services/api/app/routers/conversations.py PAGE).
  static const page = 50;

  List<ConversationOut>? _conversations;
  bool _more = false;
  String? _error;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load({bool next = false}) async {
    try {
      final answer = await _api.send('GET', '/v1/conversations',
          query: {'offset': '${next ? (_conversations?.length ?? 0) : 0}', 'limit': '$page'});
      final found = [
        for (final row in (answer! as List<dynamic>).cast<Map<String, dynamic>>()) ConversationOut.fromJson(row),
      ];
      if (!mounted) return;
      setState(() {
        _conversations = next ? [...?_conversations, ...found] : found;
        _more = found.length == page;
        _error = null;
      });
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() => _error = error.status == 404 ? s.market('closed') : marketErrorText(error, s));
    }
  }

  Future<void> _open(ConversationOut conversation) async {
    await Navigator.of(context).push(MaterialPageRoute<void>(
        builder: (_) => ConversationScreen(services: widget.services, conversationId: conversation.id)));
    if (mounted) await _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final conversations = _conversations;
    return Scaffold(
      appBar: AppBar(title: Text(s.market('messages'))),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.market('messagesIntro'), style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            if (_error != null) MarketNote(_error!, key: const Key('conversations-error')),
            if (conversations == null && _error == null)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (conversations != null && conversations.isEmpty)
              Text(s.market('messagesNone'), key: const Key('conversations-none'), textAlign: TextAlign.center),
            if (conversations != null)
              for (final c in conversations) _row(c, s),
            if (_more)
              OutlinedButton(
                key: const Key('conversations-more'),
                style: marketOutlined,
                onPressed: () => _load(next: true),
                child: Text(s.market('more')),
              ),
          ],
        ),
      ),
    );
  }

  Widget _row(ConversationOut c, Strings s) {
    final facts = [
      s.market('yourSide.${c.role}'),
      shortMoment(c.lastMessageAt),
      if (!c.open) s.market('listingGone'),
    ].join(' · ');
    return InkWell(
      key: Key('conversation-${c.id}'),
      onTap: () => _open(c),
      child: Container(
        margin: const EdgeInsets.only(bottom: DolabSpace.s),
        padding: const EdgeInsets.all(DolabSpace.m),
        decoration: BoxDecoration(border: Border.all(color: c.unread > 0 ? DolabColors.primary : DolabColors.border)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(c.title, style: TextStyle(fontWeight: c.unread > 0 ? FontWeight.w700 : FontWeight.w600)),
            const SizedBox(height: DolabSpace.xs),
            Text(facts, style: const TextStyle(color: DolabColors.textSecondary, fontSize: 14)),
            if (c.unread > 0) ...[
              const SizedBox(height: DolabSpace.xs),
              Container(
                key: Key('conversation-${c.id}-unread'),
                padding: const EdgeInsets.symmetric(horizontal: DolabSpace.s, vertical: 2),
                color: DolabColors.primary,
                child: Text(s.marketUnread(c.unread),
                    style: const TextStyle(color: DolabColors.background, fontSize: 12, fontWeight: FontWeight.w600)),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// A local date and time, like "2026-12-15 14:05", in Western digits.
String shortMoment(DateTime moment) {
  final t = moment.toLocal();
  String two(int n) => n.toString().padLeft(2, '0');
  return '${t.year}-${two(t.month)}-${two(t.day)} ${two(t.hour)}:${two(t.minute)}';
}

/// One conversation (phase 4d, PRD M6): its messages, oldest first, and a box to answer while the
/// listing is still in the market. New messages are fetched every 20 seconds while it is open.
class ConversationScreen extends StatefulWidget {
  const ConversationScreen({super.key, required this.services, required this.conversationId, this.poll = true});

  final Services services;
  final String conversationId;

  /// Fetch new messages on a timer (off in tests).
  final bool poll;

  @override
  State<ConversationScreen> createState() => _ConversationScreenState();
}

class _ConversationScreenState extends State<ConversationScreen> {
  static const pollEvery = Duration(seconds: 20);

  final _body = TextEditingController();
  ConversationDetailOut? _conversation;
  List<MessageOut> _messages = const [];
  bool _missing = false;
  bool _busy = false;
  String? _bodyError;
  String? _error;
  Timer? _timer;

  ApiClient get _api => widget.services.api;
  String get _path => '/v1/conversations/${Uri.encodeComponent(widget.conversationId)}';

  @override
  void initState() {
    super.initState();
    _load();
    if (widget.poll) _timer = Timer.periodic(pollEvery, (_) => _load());
  }

  @override
  void dispose() {
    _timer?.cancel();
    _body.dispose();
    super.dispose();
  }

  /// Fetches what came after the last message shown, and marks the conversation read.
  Future<void> _load() async {
    final last = _messages.isEmpty ? null : _messages.last.n;
    try {
      final answer = await _api.send('GET', _path, query: {if (last != null) 'after': '$last'});
      final detail = ConversationDetailOut.fromJson(answer! as Map<String, dynamic>);
      if (!mounted) return;
      setState(() {
        _conversation = detail;
        if (detail.messages.isNotEmpty) {
          final first = detail.messages.first.n;
          _messages = [..._messages.where((m) => m.n < first), ...detail.messages];
        }
        _error = null;
      });
      if (detail.unread > 0) {
        await _api.send('POST', '$_path/read', json: ReadIn(upTo: detail.messageCount).toJson());
      }
    } on ApiError catch (error) {
      if (!mounted) return;
      final s = Strings.of(context);
      setState(() {
        if (error.status == 404) {
          _missing = true;
        } else {
          _error = marketErrorText(error, s);
        }
      });
    }
  }

  Future<void> _send() async {
    final s = Strings.of(context);
    final problem = messageError(_body.text, s);
    setState(() => _bodyError = problem);
    if (problem != null) return;
    setState(() => _busy = true);
    try {
      await _api.send('POST', '$_path/messages', json: MessageIn(body: _body.text.trim()).toJson());
      _body.clear();
      await _load();
    } on ApiError catch (error) {
      // 409: the listing ended meanwhile; reading again shows that no more can be sent.
      if (error.status == 409) {
        await _load();
      } else if (mounted) {
        setState(() => _error = marketErrorText(error, s));
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final conversation = _conversation;
    return Scaffold(
      appBar: AppBar(title: Text(conversation?.title ?? s.market('messages'))),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          if (_missing) Text(s.market('notFound'), key: const Key('conversation-missing')),
          if (_error != null) MarketNote(_error!, key: const Key('conversation-error')),
          if (conversation == null && !_missing && _error == null)
            const Padding(
              padding: EdgeInsets.all(DolabSpace.xl),
              child: Center(child: CircularProgressIndicator()),
            ),
          if (conversation != null) ..._thread(conversation, s),
        ],
      ),
    );
  }

  List<Widget> _thread(ConversationDetailOut conversation, Strings s) {
    final listingId = conversation.listingId;
    return [
      Text(s.market('yourSide.${conversation.role}'), style: const TextStyle(color: DolabColors.textSecondary)),
      if (listingId != null && conversation.open)
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: TextButton(
            key: const Key('conversation-listing'),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => ListingScreen(services: widget.services, listingId: listingId))),
            child: Text(s.market('openListing')),
          ),
        )
      else
        Text(s.market('listingGone'), key: const Key('conversation-gone')),
      const SizedBox(height: DolabSpace.m),
      for (final m in _messages) _bubble(m, conversation.role, s),
      const SizedBox(height: DolabSpace.m),
      if (conversation.open) ...[
        TextField(
          key: const Key('conversation-body'),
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
        FilledButton(key: const Key('conversation-send'), onPressed: _busy ? null : _send, child: Text(s.market('sendMessage'))),
      ] else
        Text(s.market('conversationClosed'), key: const Key('conversation-closed')),
    ];
  }

  Widget _bubble(MessageOut m, String role, Strings s) {
    final mine = m.mine;
    final colour = mine ? DolabColors.background : DolabColors.textMain;
    return Align(
      key: Key('message-${m.n}'),
      alignment: mine ? AlignmentDirectional.centerEnd : AlignmentDirectional.centerStart,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 300),
        margin: const EdgeInsets.only(bottom: DolabSpace.s),
        padding: const EdgeInsets.all(DolabSpace.m),
        decoration: BoxDecoration(
          color: mine ? DolabColors.primary : null,
          border: Border.all(color: mine ? DolabColors.primary : DolabColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(mine ? s.market('you') : s.market('otherSide.$role'),
                style: TextStyle(color: colour, fontSize: 12, fontWeight: FontWeight.w600)),
            const SizedBox(height: DolabSpace.xs),
            Text(m.body, style: TextStyle(color: colour)),
            const SizedBox(height: DolabSpace.xs),
            Text(shortMoment(m.createdAt),
                textDirection: TextDirection.ltr,
                style: TextStyle(color: mine ? DolabColors.disabled : DolabColors.textSecondary, fontSize: 12)),
          ],
        ),
      ),
    );
  }
}
