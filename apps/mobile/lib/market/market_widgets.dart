import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../strings.dart';
import '../theme.dart';
import 'market.dart';

/// A message in a frame, read out when it appears.
class MarketNote extends StatelessWidget {
  const MarketNote(this.text, {super.key});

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

/// A listing's first photo, or a frame that says there is none.
class ListingThumb extends StatelessWidget {
  const ListingThumb({super.key, required this.listing, required this.baseUrl, this.size = 88});

  final ListingOut listing;
  final Uri baseUrl;
  final double size;

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final empty = Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
      child: Text(s.noPhoto, textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 12, color: DolabColors.textSecondary)),
    );
    if (listing.photos.isEmpty) return empty;
    return Image.network(
      baseUrl.resolve(listing.photos.first.thumbUrl).toString(),
      width: size,
      height: size,
      fit: BoxFit.cover,
      semanticLabel: listing.title,
      errorBuilder: (context, error, stack) => empty,
    );
  }
}

/// One listing in a list: its photo, title, price and what it is. On the seller's own listings,
/// the step it is at.
class ListingTile extends StatelessWidget {
  const ListingTile({super.key, required this.listing, required this.baseUrl, required this.onOpen});

  final ListingOut listing;
  final Uri baseUrl;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final s = Strings.of(context);
    final details = [s.marketKind(listing.kind), typeLabel(listing.type, s), if (listing.size != null) listing.size!];
    final step = listing.mine ? listing.reviewStatus : null;
    return InkWell(
      onTap: onOpen,
      child: Container(
        margin: const EdgeInsets.only(bottom: DolabSpace.s),
        padding: const EdgeInsets.all(DolabSpace.s),
        decoration: BoxDecoration(border: Border.all(color: DolabColors.border)),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ListingThumb(listing: listing, baseUrl: baseUrl),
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
                  if (step != null) ...[
                    const SizedBox(height: DolabSpace.xs),
                    Text('${s.market('stepLabel')}: ${s.marketStep(step)}',
                        key: Key('listing-${listing.id}-step'), style: const TextStyle(fontWeight: FontWeight.w600)),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

final marketOutlined = OutlinedButton.styleFrom(
  foregroundColor: DolabColors.textMain,
  side: const BorderSide(color: DolabColors.primary),
  shape: const RoundedRectangleBorder(),
  minimumSize: const Size(44, 44),
);

/// A choice in a row of choices (a condition, a report reason, stars): black when chosen.
Widget marketChip({Key? key, required String label, required bool selected, required VoidCallback onSelected}) {
  return ChoiceChip(
    key: key,
    label: Text(label),
    selected: selected,
    showCheckmark: false,
    selectedColor: DolabColors.primary,
    labelStyle: TextStyle(color: selected ? DolabColors.background : DolabColors.textMain),
    shape: const RoundedRectangleBorder(side: BorderSide(color: DolabColors.primary)),
    onSelected: (_) => onSelected(),
  );
}
