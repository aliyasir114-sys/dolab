import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import '../wardrobe/item_screen.dart';
import 'stylist.dart';

/// The stylist (phase 3, part 3c; docs/proposals/phase-3-stylist.md): today's outfits for an
/// occasion, with why, and "I'll wear it today" / "Not for me". The rules run on the server, so
/// this screen needs a connection and says so without one.
class StylistScreen extends StatefulWidget {
  const StylistScreen({super.key, required this.services});

  final Services services;

  @override
  State<StylistScreen> createState() => _StylistScreenState();
}

class _StylistScreenState extends State<StylistScreen> {
  String _occasion = occasions.first;
  OutfitsOut? _data;
  bool _loading = true;
  bool _busy = false;
  /// Why today's outfits could not be read: no connection (true), or another failure (false).
  bool? _offline;
  String? _message;

  ApiClient get _api => widget.services.api;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _offline = null;
    });
    try {
      final answer = await _api.send('GET', '/v1/outfits/today', query: {'occasion': _occasion});
      if (!mounted) return;
      setState(() => _data = OutfitsOut.fromJson(answer! as Map<String, dynamic>));
    } on ApiError catch (error) {
      if (!mounted) return;
      setState(() {
        _data = null;
        _offline = error.offline;
      });
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _act(OutfitOut outfit, {required bool wear}) async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    String message;
    try {
      if (wear) {
        await _api.send('POST', '/v1/outfits/wear', json: OutfitIn(itemIds: [for (final i in outfit.items) i.id]).toJson());
        // The items' wear counts changed: bring the device's copy up to date.
        await widget.services.syncer.pull();
        message = s.outfitWorn;
      } else {
        await _api.send('POST', '/v1/outfits/dismiss', json: DismissIn(outfitId: outfit.id).toJson());
        message = s.outfitDismissed;
      }
    } on ApiError catch (error) {
      message = error.offline ? s.needsConnection : s.conflict;
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
    await _load();
  }

  void _choose(String occasion) {
    if (occasion == _occasion) return;
    setState(() {
      _occasion = occasion;
      _message = null;
    });
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final data = _data;
    return Scaffold(
      appBar: AppBar(title: Text(s.stylist)),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(DolabSpace.m),
          children: [
            Text(s.stylistCaption, style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.xs),
            Text(s.stylistIntro),
            const SizedBox(height: DolabSpace.m),
            Text(s.occasion, style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: DolabSpace.s),
            Wrap(
              spacing: DolabSpace.s,
              runSpacing: DolabSpace.s,
              children: [for (final o in occasions) _chip(o, s)],
            ),
            const SizedBox(height: DolabSpace.m),
            if (_message != null) _Note(_message!, key: const Key('stylist-message')),
            if (_offline != null)
              _Note(_offline! ? s.needsConnection : s.unexpected, key: const Key('stylist-error')),
            if (_loading && data == null)
              const Padding(
                padding: EdgeInsets.all(DolabSpace.xl),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (data != null && data.outfits.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: DolabSpace.l),
                child: Text(s.noOutfits, key: const Key('no-outfits'), textAlign: TextAlign.center),
              ),
            if (data != null)
              for (final (i, outfit) in data.outfits.indexed)
                _OutfitCard(
                  outfit: outfit,
                  index: i,
                  busy: _busy,
                  onOpen: _open,
                  onWear: () => _act(outfit, wear: true),
                  onDismiss: () => _act(outfit, wear: false),
                ),
            if (data != null && data.leftOut > 0) _Note(s.leftOut(data.leftOut), key: const Key('left-out')),
          ],
        ),
      ),
    );
  }

  Widget _chip(String occasion, Strings s) {
    final selected = occasion == _occasion;
    return ChoiceChip(
      key: Key('occasion-$occasion'),
      label: Text(s.occasionName(occasion)),
      selected: selected,
      showCheckmark: false,
      selectedColor: DolabColors.primary,
      labelStyle: TextStyle(color: selected ? DolabColors.background : DolabColors.textMain),
      shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
      onSelected: _busy ? null : (_) => _choose(occasion),
    );
  }

  Future<void> _open(ItemOut item) async {
    await Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => ItemScreen(itemId: item.id, services: widget.services),
    ));
    if (mounted) await _load();
  }
}

class _OutfitCard extends StatelessWidget {
  const _OutfitCard({
    required this.outfit,
    required this.index,
    required this.busy,
    required this.onOpen,
    required this.onWear,
    required this.onDismiss,
  });

  final OutfitOut outfit;
  final int index;
  final bool busy;
  final void Function(ItemOut) onOpen;
  final VoidCallback onWear;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final complete = outfit.complete;
    return Container(
      key: Key('outfit-$index'),
      margin: const EdgeInsets.only(bottom: DolabSpace.m),
      padding: const EdgeInsets.all(DolabSpace.m),
      decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            spacing: DolabSpace.s,
            runSpacing: DolabSpace.xs,
            crossAxisAlignment: WrapCrossAlignment.center,
            alignment: WrapAlignment.spaceBetween,
            children: [
              Text(s.outfitTitle(index + 1), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
              Container(
                key: Key('outfit-$index-badge'),
                padding: const EdgeInsets.symmetric(horizontal: DolabSpace.s, vertical: 2),
                decoration: BoxDecoration(
                  color: complete ? DolabColors.primary : null,
                  border: Border.all(color: DolabColors.primary),
                ),
                child: Text(
                  outfitBadge(outfit, s),
                  style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600,
                      color: complete ? DolabColors.background : DolabColors.textMain),
                ),
              ),
            ],
          ),
          const SizedBox(height: DolabSpace.s),
          for (final item in outfit.items)
            ListTile(
              key: Key('outfit-$index-item-${item.id}'),
              contentPadding: EdgeInsets.zero,
              dense: true,
              onTap: () => onOpen(item),
              title: Text(item.name, style: const TextStyle(fontWeight: FontWeight.w600)),
              subtitle: Text(item.category),
            ),
          const SizedBox(height: DolabSpace.s),
          Text(s.outfitWhy, style: const TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: DolabSpace.xs),
          for (final text in reasonTexts(outfit, s))
            Padding(
              padding: const EdgeInsets.only(bottom: DolabSpace.xs),
              child: Text('• $text'),
            ),
          const SizedBox(height: DolabSpace.s),
          Wrap(
            spacing: DolabSpace.s,
            runSpacing: DolabSpace.s,
            children: [
              FilledButton(key: Key('outfit-$index-wear'), onPressed: busy ? null : onWear, child: Text(s.wearOutfit)),
              OutlinedButton(key: Key('outfit-$index-dismiss'), onPressed: busy ? null : onDismiss, child: Text(s.dismissOutfit)),
            ],
          ),
        ],
      ),
    );
  }
}

class _Note extends StatelessWidget {
  const _Note(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: DolabSpace.m),
      padding: const EdgeInsets.all(DolabSpace.m),
      decoration: BoxDecoration(border: Border.all(color: DolabColors.primary)),
      child: Semantics(liveRegion: true, child: Text(text)),
    );
  }
}
