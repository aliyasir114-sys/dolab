import 'package:dolab_api/dolab_api.dart';

import '../strings.dart';

/// The stylist's occasions (phase 3, PRD S2), in the order the screen offers them.
const occasions = ['daily', 'work', 'event', 'travel'];

/// The colour palette's names (services/api/app/photo_analysis.py PALETTE), by key, as the
/// website has them (apps/web/lib/stylist.ts). The stylist names colours by these keys.
const paletteNames = <String, (String, String)>{
  'black': ('أسود', 'black'),
  'grey': ('رمادي', 'grey'),
  'white': ('أبيض', 'white'),
  'beige': ('بيج', 'beige'),
  'brown': ('بني', 'brown'),
  'red': ('أحمر', 'red'),
  'burgundy': ('خمري', 'burgundy'),
  'pink': ('وردي', 'pink'),
  'orange': ('برتقالي', 'orange'),
  'yellow': ('أصفر', 'yellow'),
  'green': ('أخضر', 'green'),
  'olive': ('زيتي', 'olive'),
  'navy': ('كحلي', 'navy'),
  'blue': ('أزرق', 'blue'),
  'light_blue': ('أزرق فاتح', 'light blue'),
  'purple': ('بنفسجي', 'purple'),
};

String paletteName(String key, Strings s) {
  final names = paletteNames[key];
  if (names == null) return key;
  return s.isArabic ? names.$1 : names.$2;
}

/// "Complete from your wardrobe", or what the outfit lacks.
String outfitBadge(OutfitOut outfit, Strings s) =>
    outfit.complete || outfit.missing.isEmpty ? s.outfitComplete : s.outfitMissing(outfit.missing);

/// The outfit's reasons as sentences, in the server's order, leaving out any this version of
/// the app cannot word (a newer server may send more).
List<String> reasonTexts(OutfitOut outfit, Strings s) {
  final texts = <String>[];
  for (final r in outfit.reasons) {
    final text = switch (r.code) {
      'occasion' when r.occasion != null && occasions.contains(r.occasion) => s.reasonOccasion(r.occasion!),
      'one_colour' when r.colour != null => s.reasonOneColour(paletteName(r.colour!, s)),
      'same_colour' when r.colour != null => s.reasonSameColour(_capital(paletteName(r.colour!, s), s)),
      'neutrals' => s.reasonNeutrals,
      'not_worn_lately' when r.days != null => _notWorn(outfit, r, s),
      _ => null,
    };
    if (text != null) texts.add(text);
  }
  return texts;
}

String? _notWorn(OutfitOut outfit, OutfitReason r, Strings s) {
  for (final item in outfit.items) {
    if (item.id == r.itemId) return s.reasonNotWorn(item.name, r.days!);
  }
  return null;
}

// English starts the sentence with the colour.
String _capital(String name, Strings s) =>
    s.isArabic || name.isEmpty ? name : name[0].toUpperCase() + name.substring(1);
