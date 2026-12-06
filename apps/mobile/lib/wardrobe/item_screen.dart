import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../local/wardrobe_store.dart';
import '../strings.dart';
import '../theme.dart';

/// An item's card (design/Item.dc.html), read from the device's copy. Its photos come from the
/// server when there is a connection (their links are signed and expire, so they are not kept).
class ItemScreen extends StatefulWidget {
  const ItemScreen({super.key, required this.itemId, required this.store, required this.api});

  final String itemId;
  final WardrobeStore store;
  final ApiClient api;

  @override
  State<ItemScreen> createState() => _ItemScreenState();
}

class _ItemScreenState extends State<ItemScreen> {
  ItemOut? _item;
  bool _loaded = false;
  List<String> _thumbs = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final item = await widget.store.item(widget.itemId);
    if (!mounted) return;
    setState(() {
      _item = item;
      _loaded = true;
    });
    if (item == null || (await widget.store.photosOf(item.id)).isEmpty) return;
    try {
      final answer = await widget.api.send('GET', '/v1/items/${item.id}/photos');
      final photos = (answer! as List<dynamic>).map((p) => (p as Map<String, dynamic>)['thumb_url'] as String);
      if (mounted) setState(() => _thumbs = photos.map((t) => widget.api.baseUrl.resolve(t).toString()).toList());
    } on ApiError {
      // Offline, or the photos changed: the card shows without them.
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final item = _item;
    return Scaffold(
      appBar: AppBar(title: Text(item?.name ?? '')),
      body: !_loaded
          ? const Center(child: CircularProgressIndicator())
          : item == null
              ? Center(child: Text(s.itemGone, key: const Key('item-gone')))
              : ListView(
                  padding: const EdgeInsets.all(DolabSpace.m),
                  children: [
                    if (_thumbs.isEmpty)
                      Container(
                        key: const Key('no-photo'),
                        height: 160,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
                        child: Text(s.noPhoto, style: const TextStyle(color: DolabColors.textSecondary)),
                      )
                    else
                      SizedBox(
                        height: 160,
                        child: ListView(
                          scrollDirection: Axis.horizontal,
                          children: [
                            for (final url in _thumbs)
                              Padding(
                                padding: const EdgeInsetsDirectional.only(end: DolabSpace.s),
                                child: Image.network(url, height: 160, fit: BoxFit.cover,
                                    semanticLabel: item.name,
                                    errorBuilder: (context, error, stack) => const SizedBox(width: 120)),
                              ),
                          ],
                        ),
                      ),
                    const SizedBox(height: DolabSpace.m),
                    Text(item.name, key: const Key('item-name'),
                        style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
                    const SizedBox(height: DolabSpace.m),
                    _row(s.statusLabel, s.status(item.status)),
                    _row(s.category, item.category),
                    if (item.primaryColor != null) _row(s.color, item.primaryColor!),
                    if (item.secondaryColors.isNotEmpty) _row(s.otherColors, item.secondaryColors.join('، ')),
                    if (item.purchaseDate != null) _row(s.purchaseDate, item.purchaseDate!),
                    if (item.purchasePrice != null)
                      _row(s.price, '${item.purchasePrice} ${item.currency ?? ''}'.trim()),
                    _row(s.wearCount, '${item.wearCount}'),
                    _row(s.lastWorn, item.lastWornAt ?? s.neverWorn),
                    if (item.costPerWear != null)
                      _row(s.costPerWear, '${item.costPerWear} ${item.currency ?? ''}'.trim()),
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
