import 'dart:ui';

import '../stylist/stylist.dart';
import 'item_types.dart';

/// The drawings shown where an item has no photo: one per quick-pick type and a hanger for
/// everything else. The same drawings, tones and rules as the website's
/// apps/web/lib/garments.ts (test/garments_test.dart compares them). All share one box, so
/// pieces keep their proportions beside each other.
typedef Drawing = ({String shape, String folds});

const drawingSize = Size(120, 146);
const hanger = 'hanger';

const Map<String, Drawing> drawings = {
  'shirt': (
    shape: 'M44 24L52 18Q60 26 68 18L76 24 104 40 110 84 95 87 88 58V118Q60 124 32 118V58L25 87 10 84 16 40Z',
    folds:
        'M44 24L52 18 60 31 68 18 76 24 67 40 60 31 53 40ZM60 31V121M32 58L34 46M88 58L86 46M69 58H81V72H69ZM12 78L26 81M108 78L94 81',
  ),
  'tshirt': (
    shape: 'M42 22Q60 34 78 22L106 38 100 66 86 62V120Q60 126 34 120V62L20 66 14 38Z',
    folds:
        'M42 22Q60 42 78 22M34 62L36 50M86 62L84 50M34 114Q60 120 86 114M21 60L33 57M99 60L87 57',
  ),
  'trousers': (
    shape: 'M36 14H84L94 130H67L60 54 53 130H26Z',
    folds:
        'M36 14H84L85 25H35ZM60 25V54M43 26Q43 38 34 41M77 26Q77 38 86 41M45 50L41 129M75 50L79 129',
  ),
  'jeans': (
    shape: 'M34 14H86L94 130H66L60 56 54 130H26Z',
    folds:
        'M34 14H86L87 25H33ZM60 25V56M66 25Q67 40 60 45M44 26Q42 40 32 40M76 26Q78 40 88 40M27 122H54M66 122H93M44 15V24M76 15V24M36 52L32 121M84 52L88 121',
  ),
  'jalabiya': (
    shape: 'M46 14Q60 24 74 14L88 22 110 78 96 84 86 58 94 132Q60 140 26 132L34 58 24 84 10 78 32 22Z',
    folds:
        'M46 14Q60 32 74 14M60 25V62M55 62H65M44 70Q42 104 38 133M76 70Q78 104 82 133M34 58L37 40M86 58L83 40',
  ),
  'toob': (
    shape: 'M60 8Q80 8 82 28Q104 46 100 88L94 134Q58 142 24 132Q14 74 36 32Q40 8 60 8Z',
    folds:
        'M60 17Q72 19 71 34Q69 48 58 49Q47 46 48 32Q50 18 60 17ZM37 34Q66 76 98 66M29 56Q62 104 98 90M24 86Q54 124 95 114M71 38Q84 48 84 64',
  ),
  'abaya': (
    shape: 'M48 14Q60 22 72 14L86 22 112 86 95 94 88 78 98 134Q60 142 22 134L32 78 25 94 8 86 34 22Z',
    folds:
        'M48 14L60 34 72 14M60 34V138M50 40Q44 90 40 136M70 40Q76 90 80 136M32 78L38 48M88 78L82 48M11 82L27 89M109 82L93 89',
  ),
  'dress': (
    shape: 'M42 14L50 12Q60 28 70 12L78 14 82 46 76 62 102 130Q60 142 18 130L44 62 38 46Z',
    folds:
        'M50 12Q60 30 70 12M44 62Q60 68 76 62M50 66L36 134M60 67V137M70 66L84 134',
  ),
  'skirt': (
    shape: 'M40 22H80L104 122Q60 134 16 122Z',
    folds:
        'M40 22H80L83 34H37ZM48 35L36 126M60 35V128M72 35L84 126',
  ),
  'jacket': (
    shape: 'M42 20L52 14H68L78 20 102 34 112 100 96 104 88 64V122Q60 128 32 122V64L24 104 8 100 18 34Z',
    folds:
        'M52 14L44 32 52 40 60 66 68 40 76 32 68 14M60 66V125M40 88H53M67 88H80M32 64L35 46M88 64L85 46M10 92L25 96M110 92L95 96M65 78H65.5M65 92H65.5',
  ),
  'sweater': (
    shape: 'M44 22Q60 30 76 22L100 36 112 98 97 102 88 62V120Q60 126 32 120V62L23 102 8 98 20 36Z',
    folds:
        'M44 22Q60 40 76 22M47 27Q60 46 73 27M32 110Q60 116 88 110M42 112V121M52 114V123M68 114V123M78 112V121M10 90L25 94M110 90L95 94M32 62L35 46M88 62L85 46M40 66Q60 72 80 66M40 76Q60 82 80 76',
  ),
  'headscarf': (
    shape: 'M20 34Q60 4 100 34Q108 52 96 66L90 60 84 128Q74 134 64 128L62 78Q38 78 22 60Q14 46 20 34Z',
    folds:
        'M20 34Q60 58 100 34M24 48Q58 74 98 52M62 78Q80 74 90 60M70 80V128M78 76L77 129M44 28Q60 34 78 27',
  ),
  'imma': (
    shape: 'M22 74Q18 40 58 34Q102 34 100 74Q98 96 60 98Q24 96 22 74Z',
    folds:
        'M22 74Q56 32 98 60M24 82Q62 46 100 74M32 90Q70 62 98 84M34 48Q58 56 96 92M44 40Q66 42 88 44',
  ),
  'cap': (
    shape: 'M24 92Q22 46 60 44Q98 46 96 92Q60 104 24 92Z',
    folds:
        'M24 82Q60 94 96 82M60 44V88M42 48Q36 66 38 86M78 48Q84 66 82 86M28 70Q60 80 92 70',
  ),
  'shoes': (
    shape: 'M16 66Q30 74 44 60L52 58Q66 78 96 84Q110 88 108 102H16Q12 84 16 66Z',
    folds:
        'M14 94H109M52 58Q48 70 40 76M58 66L50 74M66 73L58 81M75 78L68 86M16 66Q22 80 38 78',
  ),
  'sandals': (
    shape: 'M44 22Q62 10 76 24Q86 40 80 66Q76 88 80 106Q80 126 60 128Q42 126 42 106Q46 88 40 66Q34 38 44 22Z',
    folds:
        'M60 30L39 62M60 30L81 62M39 62Q60 78 81 62M42 100Q60 90 80 100M60 30V22M42 108Q60 98 80 108',
  ),
  'bag': (
    shape: 'M22 52H98L106 124H14ZM40 52V40Q40 16 60 16Q80 16 80 40V52H74V40Q74 22 60 22Q46 22 46 40V52Z',
    folds:
        'M18 84H102M52 78H68V92H52ZM24 60H96',
  ),
  'hanger': (
    shape: 'M60 56L108 90Q112 98 102 100H18Q8 98 12 90ZM60 66L26 91H94Z',
    folds:
        'M60 56V48Q74 42 70 32Q62 22 52 32',
  ),
};

/// Case and the vowel marks an Arabic name may or may not carry ("عِمّة"), as the server folds
/// them (services/api/app/item_types.py).
String foldText(String text) => text.trim().toLowerCase().replaceAll(RegExp('[\u064B-\u0652]'), '');

final Map<String, String> _typeKeys = {
  for (final type in itemTypes)
    for (final name in [type.key, type.ar, type.en]) foldText(name): type.key,
};

final Map<String, String> _colourKeys = {
  for (final MapEntry(:key, value: names) in paletteNames.entries)
    for (final name in [key, names.$1, names.$2]) foldText(name): key,
};

/// The quick-pick key of a type as written, in either language; null for any other type.
String? typeKeyOf(String type) => _typeKeys[foldText(type)];

/// The palette key of a colour as written, in either language; null for any other colour.
String? colourKeyOf(String? colour) => colour == null ? null : _colourKeys[foldText(colour)];

enum GarmentTone { light, mid, dark }

/// How light to draw a piece: every drawing stays grey (no accent colours). No colour: light.
GarmentTone garmentTone(String? colour) {
  if (colour == null || colour.trim().isEmpty) return GarmentTone.light;
  return switch (colourKeyOf(colour)) {
    'black' || 'navy' || 'burgundy' || 'brown' => GarmentTone.dark,
    'white' || 'beige' || 'yellow' || 'pink' || 'light_blue' => GarmentTone.light,
    _ => GarmentTone.mid,
  };
}

final RegExp _token = RegExp(r'[A-Za-z]|-?\d+(?:\.\d+)?');

/// The path of a drawing: the absolute SVG commands M, L, H, V, Q and Z, which are all the
/// drawings use. Anything else is an error, so a new drawing cannot come out wrong in silence.
Path drawingPath(String data) {
  final path = Path()..fillType = PathFillType.evenOdd;
  final tokens = _token.allMatches(data).map((m) => m[0]!).toList();
  var at = 0;
  var command = '';
  var x = 0.0, y = 0.0, startX = 0.0, startY = 0.0;
  double next() => double.parse(tokens[at++]);
  while (at < tokens.length) {
    if (double.tryParse(tokens[at]) == null) {
      command = tokens[at++];
    } else if (command == 'M') {
      command = 'L'; // more points after a move are lines
    }
    switch (command) {
      case 'M':
        path.moveTo(startX = x = next(), startY = y = next());
      case 'L':
        path.lineTo(x = next(), y = next());
      case 'H':
        path.lineTo(x = next(), y);
      case 'V':
        path.lineTo(x, y = next());
      case 'Q':
        path.quadraticBezierTo(next(), next(), x = next(), y = next());
      case 'Z':
        path.close();
        x = startX;
        y = startY;
      default:
        throw FormatException('unknown path command "$command"', data);
    }
  }
  return path;
}
