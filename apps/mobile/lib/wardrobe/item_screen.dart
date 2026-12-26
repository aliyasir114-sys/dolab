import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../items/garment_view.dart';
import '../items/item_form.dart';
import '../items/item_writer.dart';
import '../items/photo_source.dart';
import '../market/market.dart';
import '../market/my_listings_screen.dart';
import '../market/sell_screen.dart';
import '../services.dart';
import '../strings.dart';
import '../theme.dart';
import 'wear_message.dart';

/// The statuses PATCH may move an item to (services/api/app/transitions.py): the four
/// editable ones among themselves and to lost; lost back to available. Donated and for sale
/// change through their own paths only.
List<String> patchTargets(String from) {
  const editable = ['available', 'laundry', 'repair', 'stored'];
  if (editable.contains(from)) return [...editable.where((s) => s != from), 'lost'];
  if (from == 'lost') return const ['available'];
  return const [];
}

/// An item's card (design/Item.dc.html), read from the device's copy. Changing its details or
/// status also works offline (W11); wearing it and its photos need a connection. Photos come
/// from the server when online (their links expire, so they are not kept).
class ItemScreen extends StatefulWidget {
  const ItemScreen({super.key, required this.itemId, required this.services});

  final String itemId;
  final Services services;

  @override
  State<ItemScreen> createState() => _ItemScreenState();
}

class _Photo {
  const _Photo(this.id, this.thumb);
  final String id;
  final String thumb;
}

class _ItemScreenState extends State<ItemScreen> {
  ItemOut? _item;
  bool _loaded = false;
  int _photoCount = 0;
  List<_Photo> _photos = const [];
  String? _message;
  bool _busy = false;

  /// Added on this device and not sent yet: the server does not have it, so it cannot be worn
  /// or given photos until it is.
  bool _onlyHere = false;

  /// A change to it waits on this device to be sent.
  bool _waiting = false;

  /// The market is open (phase 4): the card offers "Put it up for sale".
  bool _marketOpen = false;
  String? _country;

  Services get _services => widget.services;

  @override
  void initState() {
    super.initState();
    _load();
    marketStatus(_services.api).then((status) {
      if (mounted) {
        setState(() {
          _marketOpen = status.open;
          _country = status.country;
        });
      }
    });
  }

  Future<void> _sell() async {
    await Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => SellScreen(services: _services, item: _item!, country: _country),
    ));
    if (mounted) await _load();
  }

  Future<void> _myListings() async {
    await Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => MyListingsScreen(services: _services),
    ));
    if (mounted) await _load();
  }

  Future<void> _load() async {
    final item = await _services.store.item(widget.itemId);
    final count = item == null ? 0 : (await _services.store.photosOf(item.id)).length;
    final pending = (await _services.store.pending()).where((w) => w.itemId == widget.itemId).toList();
    if (!mounted) return;
    setState(() {
      _item = item;
      _loaded = true;
      _photoCount = count;
      _onlyHere = pending.any((w) => w.isCreate);
      _waiting = pending.isNotEmpty;
      if (count == 0) _photos = const [];
    });
    if (item == null || count == 0) return;
    try {
      final answer = await _services.api.send('GET', '/v1/items/${item.id}/photos');
      final photos = [
        for (final p in (answer! as List<dynamic>).cast<Map<String, dynamic>>())
          _Photo(p['id'] as String, _services.api.baseUrl.resolve(p['thumb_url'] as String).toString()),
      ];
      if (mounted) setState(() => _photos = photos);
    } on ApiError {
      // Offline, or the photos changed: the card shows without them.
    }
  }

  /// Run a write, then show what happened and read the item again.
  Future<void> _act(Future<String?> Function(Strings s) action) async {
    final s = Strings.of(context);
    setState(() {
      _busy = true;
      _message = null;
    });
    String? message;
    try {
      message = await action(s);
    } on ApiError catch (error) {
      message = error.offline
          ? s.needsConnection
          : error.code == 'item_listed'
              ? s.photosListed
              : error.status == 413 || error.status == 415 || error.status == 422
                  ? s.photoRefused
                  : s.conflict;
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = message;
    });
    await _load();
  }

  Future<void> _wear() async {
    setState(() {
      _busy = true;
      _message = null;
    });
    await wearWithUndo(context, _services, _item!, () async {
      if (mounted) await _load();
    });
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _changeStatus(String to) => _act((s) async {
        final outcome = await _services.writer.update(_item!, {'status': to});
        return switch (outcome) {
          WriteOutcome.saved => s.statusChanged,
          WriteOutcome.replaced => s.replaced,
          WriteOutcome.reloaded => s.reloaded,
          WriteOutcome.queued => s.editedOffline,
        };
      });

  Future<void> _edit() async {
    final message = await Navigator.of(context).push<String>(MaterialPageRoute(
      builder: (_) => ItemFormScreen(services: _services, item: _item),
    ));
    if (!mounted) return;
    setState(() => _message = message);
    await _load();
  }

  Future<void> _addPhoto(PhotoFrom from) async {
    final picked = await _services.photos.pick(from);
    if (picked == null || !mounted) return;
    await _act((s) async {
      await _services.writer.addPhoto(_item!.id, picked.bytes, picked.filename, picked.contentType);
      return s.photoAdded;
    });
  }

  Future<bool> _confirm(String title, String body, String confirm) async {
    final s = Strings.of(context);
    final answer = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(body),
        shape: const RoundedRectangleBorder(),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(false), child: Text(s.cancel)),
          TextButton(key: const Key('confirm'), onPressed: () => Navigator.of(context).pop(true), child: Text(confirm)),
        ],
      ),
    );
    return answer ?? false;
  }

  Future<void> _deletePhoto(_Photo photo) async {
    final s = Strings.of(context);
    if (!await _confirm(s.deletePhoto, s.deletePhotoBody, s.deletePhoto)) return;
    await _act((s) async {
      await _services.writer.deletePhoto(_item!.id, photo.id);
      return s.photoDeleted;
    });
  }

  Future<void> _delete() async {
    final s = Strings.of(context);
    if (!await _confirm(s.deleteTitle, s.deleteBody, s.deleteConfirm)) return;
    setState(() => _busy = true);
    try {
      await _services.writer.delete(_item!.id);
      if (mounted) Navigator.of(context).pop();
    } on ApiError catch (error) {
      if (mounted) {
        setState(() {
          _busy = false;
          _message = error.offline ? s.needsConnection : s.conflict;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final item = _item;
    if (!_loaded) return const Scaffold(body: Center(child: CircularProgressIndicator()));
    if (item == null) {
      return Scaffold(appBar: AppBar(), body: Center(child: Text(s.itemGone, key: const Key('item-gone'))));
    }
    // Buyers see a listed item's photos, so it takes no new one until its listing ends (phase 4h).
    final listed = item.status == 'for_sale';
    final targets = patchTargets(item.status);
    return Scaffold(
      appBar: AppBar(
        title: Text(item.name),
        actions: [IconButton(key: const Key('edit'), tooltip: s.edit, onPressed: _busy ? null : _edit, icon: const Icon(Icons.edit))],
      ),
      body: ListView(
        padding: const EdgeInsets.all(DolabSpace.m),
        children: [
          if (_message != null)
            Container(
              margin: const EdgeInsets.only(bottom: DolabSpace.m),
              padding: const EdgeInsets.all(DolabSpace.m),
              decoration: BoxDecoration(border: Border.all(color: DolabColors.primary)),
              child: Semantics(liveRegion: true, child: Text(_message!, key: const Key('item-message'))),
            ),
          if (_waiting)
            Padding(
              padding: const EdgeInsets.only(bottom: DolabSpace.m),
              child: Text(_onlyHere ? s.pendingItemNote : s.pendingEditNote,
                  key: const Key('item-pending'), style: const TextStyle(color: DolabColors.textSecondary)),
            ),
          _photosRow(s),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  key: const Key('add-camera'),
                  onPressed: _busy || _onlyHere || listed || _photoCount >= 6 ? null : () => _addPhoto(PhotoFrom.camera),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: Text(s.camera),
                  style: _outlined,
                ),
              ),
              const SizedBox(width: DolabSpace.s),
              Expanded(
                child: OutlinedButton.icon(
                  key: const Key('add-gallery'),
                  onPressed: _busy || _onlyHere || listed || _photoCount >= 6 ? null : () => _addPhoto(PhotoFrom.gallery),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: Text(s.gallery),
                  style: _outlined,
                ),
              ),
            ],
          ),
          if (listed)
            Text(s.photosListed, key: const Key('photos-listed'), style: const TextStyle(color: DolabColors.textSecondary))
          else if (_photoCount >= 6)
            Text(s.photosFull, style: const TextStyle(color: DolabColors.textSecondary)),
          const SizedBox(height: DolabSpace.m),
          Text(item.name, key: const Key('item-name'), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
          const SizedBox(height: DolabSpace.m),
          _row(s.statusLabel, s.status(item.status)),
          _row(s.category, item.category),
          if (item.primaryColor != null) _row(s.color, item.primaryColor!),
          if (item.secondaryColors.isNotEmpty) _row(s.otherColors, item.secondaryColors.join('، ')),
          if (item.purchaseDate != null) _row(s.purchaseDate, item.purchaseDate!),
          if (item.purchasePrice != null) _row(s.price, '${item.purchasePrice} ${item.currency ?? ''}'.trim()),
          _row(s.wearCount, '${item.wearCount}'),
          _row(s.lastWorn, item.lastWornAt ?? s.neverWorn),
          if (item.costPerWear != null) _row(s.costPerWear, '${item.costPerWear} ${item.currency ?? ''}'.trim()),
          const SizedBox(height: DolabSpace.l),
          FilledButton(
            key: const Key('wear'),
            onPressed: _busy || _onlyHere || item.status != 'available' ? null : _wear,
            child: Text(s.wearToday),
          ),
          if (item.status != 'available')
            Padding(
              padding: const EdgeInsets.only(top: DolabSpace.xs),
              child: Text(s.cannotWear, style: const TextStyle(color: DolabColors.textSecondary)),
            ),
          if (_marketOpen && canSell(item.status)) ...[
            const SizedBox(height: DolabSpace.s),
            OutlinedButton(
              key: const Key('sell'),
              onPressed: _busy || _onlyHere ? null : _sell,
              style: _outlined,
              child: Text(s.market('sell')),
            ),
          ],
          if (_marketOpen && item.status == 'for_sale')
            Padding(
              padding: const EdgeInsets.only(top: DolabSpace.s),
              child: TextButton(
                key: const Key('on-sale'),
                onPressed: _myListings,
                child: Text(s.market('onSale'), style: const TextStyle(decoration: TextDecoration.underline)),
              ),
            ),
          const SizedBox(height: DolabSpace.l),
          Text(s.changeStatus, style: const TextStyle(fontWeight: FontWeight.w600)),
          const SizedBox(height: DolabSpace.s),
          if (targets.isEmpty)
            Text(s.statusLocked, style: const TextStyle(color: DolabColors.textSecondary))
          else
            Wrap(
              spacing: DolabSpace.s,
              runSpacing: DolabSpace.s,
              children: [
                for (final to in targets)
                  OutlinedButton(
                    key: Key('status-$to'),
                    onPressed: _busy ? null : () => _changeStatus(to),
                    style: _outlined,
                    child: Text(s.status(to)),
                  ),
              ],
            ),
          const SizedBox(height: DolabSpace.xl),
          TextButton(
            key: const Key('delete'),
            onPressed: _busy ? null : _delete,
            child: Text(s.deleteItem, style: const TextStyle(decoration: TextDecoration.underline)),
          ),
        ],
      ),
    );
  }

  static final _outlined = OutlinedButton.styleFrom(
    foregroundColor: DolabColors.textMain,
    side: const BorderSide(color: DolabColors.primary),
    shape: const RoundedRectangleBorder(),
    minimumSize: const Size(44, 44),
  );

  Widget _photosRow(Strings s) {
    if (_photos.isEmpty) {
      return Container(
        key: const Key('no-photo'),
        height: 160,
        margin: const EdgeInsets.only(bottom: DolabSpace.s),
        decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
        child: Stack(
          fit: StackFit.expand,
          children: [
            GarmentView(type: _item!.category, colour: _item!.primaryColor),
            PositionedDirectional(
              start: DolabSpace.s,
              bottom: DolabSpace.xs,
              child: Text(s.noPhoto, style: const TextStyle(color: DolabColors.textMain, fontSize: 12)),
            ),
          ],
        ),
      );
    }
    return Container(
      height: 160,
      margin: const EdgeInsets.only(bottom: DolabSpace.s),
      child: ListView(
        scrollDirection: Axis.horizontal,
        children: [
          for (final photo in _photos)
            Padding(
              padding: const EdgeInsetsDirectional.only(end: DolabSpace.s),
              child: Stack(
                children: [
                  Image.network(photo.thumb, height: 160, fit: BoxFit.cover, semanticLabel: _item!.name,
                      errorBuilder: (context, error, stack) => const SizedBox(width: 120, height: 160)),
                  PositionedDirectional(
                    top: 0,
                    end: 0,
                    child: IconButton(
                      key: Key('delete-photo-${photo.id}'),
                      tooltip: s.deletePhoto,
                      onPressed: _busy ? null : () => _deletePhoto(photo),
                      style: IconButton.styleFrom(backgroundColor: DolabColors.background),
                      icon: const Icon(Icons.close),
                    ),
                  ),
                ],
              ),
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
          SizedBox(width: 140, child: Text(label, style: const TextStyle(color: DolabColors.textSecondary))),
          Expanded(child: Text(value)),
        ],
      ),
    );
  }
}
