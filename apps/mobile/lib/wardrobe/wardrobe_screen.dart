import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../account/account_screen.dart';
import '../api/api_client.dart';
import '../auth/session.dart';
import '../items/garment_view.dart';
import '../items/item_form.dart';
import '../items/item_types.dart';
import '../items/unworn.dart';
import '../services.dart';
import '../strings.dart';
import '../market/market.dart';
import '../heritage/heritage_screen.dart';
import '../market/market_screen.dart';
import '../stylist/stylist.dart';
import '../stylist/stylist_screen.dart';
import '../sync/syncer.dart';
import '../theme.dart';
import 'item_screen.dart';
import 'wear_message.dart';

const statuses = ['available', 'laundry', 'repair', 'stored', 'for_sale', 'donated', 'lost', 'sold'];

/// My wardrobe (design/Wardrobe.dc.html): the device's copy, shown at once, then brought up to
/// date. Filters by status, type and colour, search by name or type, "I'll wear it today" on
/// each available item, pull down to sync again. Works offline:
/// items added or changed without a connection show here at once, marked as not sent yet,
/// and are sent when the app syncs again, including when it comes back to the front (W11).
class WardrobeScreen extends StatefulWidget {
  const WardrobeScreen({
    super.key,
    required this.session,
    required this.services,
    required this.onSwitchLanguage,
  });

  final Session session;
  final Services services;
  final VoidCallback onSwitchLanguage;

  @override
  State<WardrobeScreen> createState() => _WardrobeScreenState();
}

class _WardrobeScreenState extends State<WardrobeScreen> with WidgetsBindingObserver {
  final _search = TextEditingController();
  String? _status;
  bool _unwornOnly = false;
  int _unwornDays = unwornDefaultDays;
  int _unwornCount = 0;
  List<ItemOut> _all = const [];
  List<ItemOut> _shown = const [];
  SyncOutcome? _outcome;
  bool _loaded = false;
  String? _message;
  Set<String> _waiting = const {};

  /// Added on this device and not sent yet: the server cannot record a wear for them.
  Set<String> _onlyHere = const {};
  String? _type;
  String? _colour;
  String? _wearing;

  /// Links to the items' first photos, by item id. They expire, so they are read again with
  /// each sync and never kept on the device.
  Map<String, String> _covers = const {};
  List<String> _dropped = const [];

  /// Whether the market is open for this account (phase 4): its button shows only then.
  MarketStatusOut _market = const MarketStatusOut(open: false, reviewer: false);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    widget.services.writer.undone.addListener(_load);
    _load().then((_) => _sync());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.services.writer.undone.removeListener(_load);
    _search.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    // Back in front: send what waits on the device and read what changed elsewhere.
    if (state == AppLifecycleState.resumed) _sync();
  }

  Future<void> _load() async {
    final all = await widget.services.store.items();
    final days = unwornDays(await widget.services.store.settings());
    final now = widget.services.now();
    final unwornOnly = _unwornOnly && days > 0;
    var shown = await widget.services.store.items(
        status: unwornOnly ? null : _status, query: _search.text, type: _type, colour: _colour);
    if (unwornOnly) shown = [for (final item in shown) if (isUnworn(item, days, now)) item];
    final pending = await widget.services.store.pending();
    if (!mounted) return;
    setState(() {
      _all = all;
      _shown = shown;
      _unwornOnly = unwornOnly;
      _unwornDays = days;
      _unwornCount = all.where((item) => isUnworn(item, days, now)).length;
      _waiting = {for (final write in pending) write.itemId};
      _onlyHere = {for (final write in pending) if (write.isCreate) write.itemId};
      _loaded = true;
    });
  }

  Future<void> _readMarket() async {
    final market = await marketStatus(widget.services.api);
    if (mounted) setState(() => _market = market);
  }

  /// The photos' links, if the wardrobe has any photo. Without a connection the drawings stay.
  Future<void> _readCovers() async {
    const size = 200;
    var any = false;
    for (final item in _all) {
      if ((await widget.services.store.photosOf(item.id)).isNotEmpty) {
        any = true;
        break;
      }
    }
    final covers = <String, String>{};
    try {
      for (var offset = 0; any; offset += size) {
        final answer = await widget.services.api.send('GET', '/v1/items', query: {'limit': '$size', 'offset': '$offset'});
        final items = [for (final i in answer! as List<dynamic>) ItemOut.fromJson(i as Map<String, dynamic>)];
        for (final item in items) {
          final url = item.coverThumbUrl;
          if (url != null) covers[item.id] = widget.services.api.baseUrl.resolve(url).toString();
        }
        any = items.length == size;
      }
    } on ApiError {
      return;
    }
    if (mounted) setState(() => _covers = covers);
  }

  Future<void> _wear(ItemOut item) async {
    if (_wearing != null) return;
    setState(() => _wearing = item.id);
    await wearWithUndo(context, widget.services, item, () async {
      if (mounted) await _load();
    });
    if (mounted) setState(() => _wearing = null);
  }

  Future<void> _sync() async {
    final outcome = await widget.services.syncer.pull();
    await _readMarket();
    final dropped = widget.services.syncer.takeDropped();
    if (!mounted) return;
    final s = Strings.of(context);
    setState(() {
      _outcome = outcome;
      if (dropped.isNotEmpty) _dropped = [for (final d in dropped) s.dropped(d.reason.name, d.itemName)];
    });
    await _load();
    if (outcome == SyncOutcome.synced) await _readCovers();
  }

  Future<void> _signOut() async {
    await widget.session.signOut();
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final now = widget.services.now();
    final searching = _search.text.trim().isNotEmpty || _type != null || _colour != null;
    final available = _all.where((i) => i.status == 'available').length;
    return Scaffold(
      appBar: AppBar(
        title: Text(s.wardrobeTitle),
        actions: [
          TextButton(onPressed: widget.onSwitchLanguage, child: Text(s.switchLanguage)),
          IconButton(
            key: const Key('stylist'),
            tooltip: s.stylist,
            onPressed: () async {
              await Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => StylistScreen(services: widget.services),
              ));
              await _load();
            },
            icon: const Icon(Icons.checkroom_outlined),
          ),
          if (_market.open)
            IconButton(
              key: const Key('market'),
              tooltip: s.market('title'),
              onPressed: () async {
                await Navigator.of(context).push(MaterialPageRoute<void>(
                  builder: (_) => MarketScreen(services: widget.services, reviewer: _market.reviewer, country: _market.country),
                ));
                await _load();
                await _readMarket(); // the country may have been chosen there
              },
              icon: const Icon(Icons.storefront_outlined),
            ),
          IconButton(
            key: const Key('heritage'),
            tooltip: s.heritage('title'),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(
              builder: (_) => HeritageScreen(services: widget.services),
            )),
            icon: const Icon(Icons.public),
          ),
          IconButton(
            key: const Key('account'),
            tooltip: s.account,
            onPressed: () async {
              await Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => AccountScreen(session: widget.session, services: widget.services),
              ));
              if (mounted && widget.session.state == SessionState.signedIn) await _readMarket(); // the country may have changed
            },
            icon: const Icon(Icons.person_outline),
          ),
          IconButton(
            key: const Key('sign-out'),
            tooltip: s.signOut,
            onPressed: _signOut,
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        key: const Key('add-item'),
        onPressed: _add,
        backgroundColor: DolabColors.primary,
        foregroundColor: DolabColors.background,
        shape: const RoundedRectangleBorder(),
        label: Text(s.addItem),
      ),
      body: RefreshIndicator(
        color: DolabColors.primary,
        onRefresh: _sync,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(DolabSpace.m, DolabSpace.m, DolabSpace.m, 96),
          children: [
            if (_outcome == SyncOutcome.offline) _Note(s.offlineCopy, key: const Key('offline-note')),
            if (_outcome == SyncOutcome.failed) _Note(s.syncFailed, key: const Key('failed-note')),
            if (_message != null) _Note(_message!, key: const Key('wardrobe-message')),
            for (final (i, note) in _dropped.indexed) _Note(note, key: Key('dropped-$i')),
            if (_waiting.isNotEmpty) _Note(s.pendingCount(_waiting.length), key: const Key('pending-note')),
            Text(s.summary(_all.length, available), key: const Key('summary'),
                style: const TextStyle(color: DolabColors.textSecondary)),
            const SizedBox(height: DolabSpace.m),
            if (_unwornCount > 0 && !_unwornOnly)
              Container(
                key: const Key('unworn-note'),
                margin: const EdgeInsets.only(bottom: DolabSpace.m),
                padding: const EdgeInsetsDirectional.fromSTEB(DolabSpace.m, DolabSpace.s, DolabSpace.s, DolabSpace.s),
                decoration: BoxDecoration(border: Border.all(color: DolabColors.primary)),
                child: Row(
                  children: [
                    Expanded(child: Text(s.unwornNote(_unwornCount, _unwornDays))),
                    TextButton(
                      key: const Key('unworn-show'),
                      onPressed: () => _choose(null, unworn: true),
                      child: Text(s.unwornShow, style: const TextStyle(decoration: TextDecoration.underline)),
                    ),
                  ],
                ),
              ),
            TextField(
              key: const Key('search'),
              controller: _search,
              decoration: InputDecoration(hintText: s.search, prefixIcon: const Icon(Icons.search)),
              onChanged: (_) => _load(),
            ),
            const SizedBox(height: DolabSpace.s),
            Row(
              children: [
                Expanded(
                  child: _choice('type', s.anyType, _type,
                      {for (final type in itemTypes) type.key: typeName(type, arabic: s.isArabic)}, (v) => _type = v),
                ),
                const SizedBox(width: DolabSpace.s),
                Expanded(
                  child: _choice('colour', s.anyColour, _colour,
                      {for (final key in paletteNames.keys) key: paletteName(key, s)}, (v) => _colour = v),
                ),
              ],
            ),
            if (searching)
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: TextButton(
                  key: const Key('clear-search'),
                  onPressed: () {
                    _search.clear();
                    setState(() => _type = _colour = null);
                    _load();
                  },
                  child: Text(s.clearSearch, style: const TextStyle(decoration: TextDecoration.underline)),
                ),
              ),
            const SizedBox(height: DolabSpace.s),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  _filter(s.all, null),
                  if (_unwornDays > 0) _filter(s.unwornFilter, null, unworn: true),
                  for (final code in statuses) _filter(s.status(code), code),
                ],
              ),
            ),
            const SizedBox(height: DolabSpace.s),
            if (_loaded && _shown.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: DolabSpace.xl),
                child: Text(
                  _all.isEmpty
                      ? s.empty
                      : (searching
                          ? s.noMatch
                          : (_unwornOnly ? s.emptyUnworn(_unwornDays) : s.emptyFilter)),
                  key: const Key('empty'),
                  textAlign: TextAlign.center,
                ),
              ),
            for (final item in _shown)
              _ItemTile(
                item: item,
                waiting: _waiting.contains(item.id),
                photoUrl: _covers[item.id],
                wornToday: item.lastWornAt != null && !unwornSince(item).isBefore(DateTime(now.year, now.month, now.day)),
                onOpen: () => _open(item),
                onWear: item.status != 'available' || _onlyHere.contains(item.id) ? null : () => _wear(item),
              ),
          ],
        ),
      ),
    );
  }

  /// A list that narrows the wardrobe at once; its first choice takes the filter off.
  Widget _choice(String name, String any, String? value, Map<String, String> choices, void Function(String?) set) {
    return DropdownButtonFormField<String?>(
      // The key changes with the value, so "clear" shows in the field too.
      key: Key('choose-$name-${value ?? 'any'}'),
      initialValue: value,
      isExpanded: true,
      decoration: const InputDecoration(
          contentPadding: EdgeInsets.symmetric(horizontal: DolabSpace.m, vertical: DolabSpace.s)),
      items: [
        DropdownMenuItem(child: Text(any, overflow: TextOverflow.ellipsis)),
        for (final MapEntry(:key, value: label) in choices.entries)
          DropdownMenuItem(value: key, child: Text(label, overflow: TextOverflow.ellipsis)),
      ],
      onChanged: (chosen) {
        setState(() => set(chosen));
        _load();
      },
    );
  }

  Widget _filter(String label, String? code, {bool unworn = false}) {
    final selected = unworn ? _unwornOnly : (!_unwornOnly && _status == code);
    return Padding(
      padding: const EdgeInsetsDirectional.only(end: DolabSpace.s),
      child: ChoiceChip(
        key: Key(unworn ? 'filter-unworn' : 'filter-${code ?? 'all'}'),
        label: Text(label),
        selected: selected,
        showCheckmark: false,
        selectedColor: DolabColors.primary,
        labelStyle: TextStyle(color: selected ? DolabColors.background : DolabColors.textMain),
        shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
        onSelected: (_) => _choose(code, unworn: unworn),
      ),
    );
  }

  /// One filter at a time: a status, all items, or the items not worn lately.
  void _choose(String? code, {bool unworn = false}) {
    setState(() {
      _status = code;
      _unwornOnly = unworn;
    });
    _load();
  }

  Future<void> _open(ItemOut item) async {
    await Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => ItemScreen(itemId: item.id, services: widget.services),
    ));
    setState(() {
      _message = null;
      _dropped = const [];
    });
    await _load();
  }

  Future<void> _add() async {
    final message = await Navigator.of(context).push<String>(MaterialPageRoute(
      builder: (_) => ItemFormScreen(services: widget.services),
    ));
    if (!mounted) return;
    setState(() => _message = message);
    await _load();
  }
}

class _ItemTile extends StatelessWidget {
  const _ItemTile({
    required this.item,
    required this.waiting,
    required this.wornToday,
    required this.onOpen,
    this.photoUrl,
    this.onWear,
  });

  final ItemOut item;
  final bool waiting;
  final bool wornToday;
  final String? photoUrl;
  final VoidCallback onOpen;

  /// Null where a wear cannot be recorded: an item that is not available, or not sent yet.
  final VoidCallback? onWear;

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    const secondary = TextStyle(color: DolabColors.textSecondary);
    return Card(
      key: Key('item-${item.id}'),
      elevation: 0,
      color: DolabColors.surface,
      clipBehavior: Clip.antiAlias,
      shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.border)),
      margin: const EdgeInsets.only(bottom: DolabSpace.s),
      child: InkWell(
        onTap: onOpen,
        // The picture is as tall as the text beside it, however long or large that is.
        child: Stack(
          children: [
            PositionedDirectional(
              start: 0,
              top: 0,
              bottom: 0,
              width: 88,
              child: GarmentView(type: item.category, colour: item.primaryColor, photoUrl: photoUrl),
            ),
            ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 108, minWidth: double.infinity),
              child: Padding(
                padding: const EdgeInsetsDirectional.fromSTEB(88 + DolabSpace.m, DolabSpace.s, DolabSpace.m, DolabSpace.s),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(item.name, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                    Text(
                      [
                        item.category,
                        if (item.primaryColor != null) item.primaryColor!,
                        if (waiting) s.pendingTag,
                      ].join(' · '),
                      style: secondary,
                    ),
                    Text(s.status(item.status), style: secondary),
                    if (onWear != null)
                      Semantics(
                        label: '${wornToday ? s.wearToday : s.wearOutfit}: ${item.name}',
                        button: true,
                        enabled: !wornToday,
                        onTap: wornToday ? null : onWear,
                        excludeSemantics: true,
                        child: TextButton.icon(
                          key: Key('wear-${item.id}'),
                          onPressed: wornToday ? null : onWear,
                          style: TextButton.styleFrom(
                            padding: EdgeInsets.zero,
                            disabledForegroundColor: DolabColors.textSecondary,
                          ),
                          icon: wornToday ? const Icon(Icons.check, size: 18) : null,
                          label: Text(
                            wornToday ? s.wearToday : s.wearOutfit,
                            style: TextStyle(
                                fontWeight: FontWeight.w600, decoration: wornToday ? null : TextDecoration.underline),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ],
        ),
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
